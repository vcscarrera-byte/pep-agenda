"""Parser híbrido de PDFs de consulta PEP Oncologia D'Or.

Extrai dados estruturados dos PDFs usando regex para campos fixos
e LLM (Claude API) para texto livre complexo.
"""

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

import pdfplumber
from rich.console import Console

console = Console()


@dataclass
class ClinicalData:
    """Dados clínicos extraídos do PDF de consulta."""

    # Identificação
    paciente_id: Optional[str] = None
    pdf_path: Optional[str] = None
    nome: Optional[str] = None
    data_nascimento: Optional[str] = None
    idade: Optional[str] = None
    prontuario: Optional[str] = None
    convenio: Optional[str] = None
    data_consulta: Optional[str] = None
    tipo_consulta: Optional[str] = None

    # Diagnóstico
    cid_codigo: Optional[str] = None
    cid_descricao: Optional[str] = None

    # Sumário clínico
    historico_resumo: Optional[str] = None
    estadiamento: Optional[str] = None
    gleason: Optional[str] = None

    # Antecedentes
    antecedentes_pessoais: Optional[str] = None
    antecedentes_familiares: Optional[str] = None  # JSON
    ocupacao: Optional[str] = None
    tabagismo: Optional[str] = None
    etilismo: Optional[str] = None

    # Alergias e medicamentos
    alergias: Optional[str] = None
    medicamentos_em_uso: Optional[str] = None

    # Evolução
    evolucao: Optional[str] = None

    # Performance status
    ecog: Optional[str] = None
    karnofsky: Optional[str] = None

    # Sinais vitais
    peso: Optional[float] = None
    altura: Optional[float] = None
    imc: Optional[float] = None
    pas: Optional[str] = None
    pad: Optional[str] = None

    # Exames
    exames_lab: Optional[str] = None  # JSON
    exames_imagem: Optional[str] = None  # JSON

    # Impressão e conduta
    impressao: Optional[str] = None
    conduta: Optional[str] = None

    # Metadados de parsing
    parse_status: str = "pending"
    parse_notes: Optional[str] = None


def extract_pdf_text(pdf_path: str) -> str:
    """Extrai texto do PDF, lidando com envelope PKCS#7."""
    with open(pdf_path, "rb") as f:
        data = f.read()

    # Check if wrapped in PKCS#7 signature
    pdf_start = data.find(b"%PDF")
    if pdf_start < 0:
        raise ValueError(f"Não encontrou %PDF em {pdf_path}")

    if pdf_start > 0:
        # Wrapped in PKCS#7 — extract raw PDF
        eof = data.rfind(b"%%EOF")
        if eof < 0:
            eof = len(data)
        else:
            eof += 5
        data = data[pdf_start:eof]

    # Write to temp and extract text
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name

    try:
        full_text = ""
        with pdfplumber.open(tmp_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        return full_text
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def _clean_section(text: str) -> str:
    """Remove whitespace extra e linhas de assinatura digital."""
    # Remove footer de assinatura digital
    text = re.sub(
        r"Pág\.\s*\d+\s*de\s*\d+.*?(?=\n[A-Z]|\Z)",
        "",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(r"Documento assinado digitalmente.*?(?=\n[A-Z]|\Z)", "", text, flags=re.DOTALL)
    text = re.sub(r"Para comprovar a autenticidade.*?(?=\n[A-Z]|\Z)", "", text, flags=re.DOTALL)
    text = re.sub(r"Estado da assinatura:.*", "", text)
    text = re.sub(r"QzE\w+", "", text)
    text = re.sub(r"Consulta\nTipo:.*?Data de Finalização da Consulta:.*?\n", "", text, flags=re.DOTALL)
    text = re.sub(r"Dados do Paciente\n.*?(?=\n\n|\n[A-Z])", "", text, flags=re.DOTALL)
    return text.strip()


def _extract_between(text: str, start: str, end: str | list[str]) -> str:
    """Extrai texto entre dois marcadores de seção."""
    if isinstance(end, str):
        end = [end]

    pattern_start = re.escape(start)
    match = re.search(pattern_start, text)
    if not match:
        return ""

    remaining = text[match.end():]

    # Find the closest end marker
    best_pos = len(remaining)
    for e in end:
        m = re.search(re.escape(e), remaining)
        if m and m.start() < best_pos:
            best_pos = m.start()

    return remaining[:best_pos].strip()


# Mapeamento de palavras-chave no histórico para CID
_CID_KEYWORDS = [
    # Urológicos
    (r"próstata|prostatectomia|prostát|PSA\s*(?:i|inicial)|Gleason|PSMA", "C61", "Neoplasia Maligna Da Próstata"),
    (r"(?:câncer|neoplasia|carcinoma|tumor)\s*(?:de\s*)?rim|nefrectomia|renal\s*(?:cell|carcinoma)", "C64", "Neoplasia Maligna Do Rim"),
    (r"bexiga|vesical|cistectomia|urotelial", "C67", "Neoplasia Maligna Da Bexiga"),
    (r"testícul[oa]|orquiectomia|seminoma|não.seminoma|teratoma", "C62", "Neoplasia Maligna Dos Testículos"),
    (r"pênis|penectomia|penian", "C60", "Neoplasia Maligna Do Pênis"),
    (r"adrenal|supra.?renal|feocromocitoma", "C74", "Neoplasia Maligna Da Glândula Supra-renal"),
    # Tórax
    (r"pulm[ãõ]|pulmão|brônquio|CPNPC|CPPC|não.pequenas.células", "C34", "Neoplasia Maligna Dos Brônquios E Dos Pulmões"),
    # Cabeça e pescoço
    (r"orofaringe|amígdala|base\s*de\s*língua|HPV.*orofaringe", "C10", "Neoplasia Maligna Da Orofaringe"),
    (r"nasofaringe|cavum", "C11", "Neoplasia Maligna Da Nasofaringe"),
    (r"laringe|laringectomia|glótica", "C32", "Neoplasia Maligna Da Laringe"),
    (r"tireóide|tireoidectomia|tireoide|carcinoma\s*papilar|carcinoma\s*folicular", "C73", "Neoplasia Maligna Da Glândula Tireóide"),
    # GI
    (r"colorretal|cólon|reto|colectomia|retossigmoide", "C20", "Neoplasia Maligna Do Reto"),
    (r"estômago|gástric|gastrectomia", "C16", "Neoplasia Maligna Do Estômago"),
    (r"esôfago|esofagectomia", "C15", "Neoplasia Maligna Do Esôfago"),
    (r"pâncreas|pancreát|pancreatectomia", "C25", "Neoplasia Maligna Do Pâncreas"),
    (r"fígado|hepatocarcinoma|hepatocelular|HCC", "C22", "Neoplasia Maligna Do Fígado"),
    # Mama
    (r"mama|mastectomia|trastuzumab|HER2.*mama", "C50", "Neoplasia Maligna Da Mama"),
    # Outros
    (r"melanoma", "C43", "Melanoma Maligno Da Pele"),
    (r"sarcoma|lipossarcoma|leiomiossarcoma", "C49", "Neoplasia Maligna Do Tecido Conjuntivo"),
    (r"linfoma", "C85", "Linfoma Não-Hodgkin"),
    (r"mieloma", "C90", "Mieloma Múltiplo"),
    # Sem neoplasia
    (r"[Ss]em neoplasia|[Ss]em suspeita|[Cc]heck.?up|[Aa]companh.*clínico(?!.*(?:câncer|neoplasia|carcinoma))", "Z00", "Exame Geral E Investigação"),
]


def _infer_cid_from_context(text: str) -> tuple[str | None, str | None]:
    """Tenta inferir CID a partir de palavras-chave no histórico/evolução."""
    search_text = text.lower()
    # Also search in original case for acronyms
    for pattern, cid, desc in _CID_KEYWORDS:
        if re.search(pattern, text, re.IGNORECASE):
            return cid, desc
    return None, None


def parse_regex(text: str) -> ClinicalData:
    """Extrai campos estruturados do texto do PDF usando regex."""
    data = ClinicalData()
    notes = []

    # --- Detect document type ---
    is_obito = "Registro de Óbito" in text
    if is_obito:
        data.tipo_consulta = "Registro de Óbito"
        m = re.search(r"Nome:\s*(.+?)(?:\s{2,}|Nº)", text)
        if m:
            data.nome = m.group(1).strip()
        m = re.search(r"Nº Prontuário:\s*(\d+)", text)
        if m:
            data.prontuario = m.group(1)
        m = re.search(r"Convênio:\s*(.+?)(?:\n|Data)", text)
        if m:
            data.convenio = m.group(1).strip()
        m = re.search(r"Data:\s*(\d{2}/\d{2}/\d{4})", text)
        if m:
            data.data_consulta = m.group(1)
        m = re.search(r"Classificação de Óbito:\s*(.+?)(?:\n)", text)
        if m:
            data.impressao = m.group(1).strip()
        obs = _extract_between(text, "Observação:", ["Dr.", "Dra.", "CRM:", "Pág."])
        if obs:
            data.evolucao = obs.strip()
        data.parse_status = "partial"
        data.parse_notes = "Registro de Óbito"
        return data

    is_adendo = "Relatório de Adendo" in text or "Adendo de Internação" in text
    if is_adendo:
        data.tipo_consulta = "Adendo de Internação"
        m = re.search(r"Nome:\s*(.+?)(?:\s{2,}|Nº)", text)
        if m:
            data.nome = m.group(1).strip()
        m = re.search(r"Nº Prontuário:\s*(\d+)", text)
        if m:
            data.prontuario = m.group(1)
        m = re.search(r"Convênio:\s*(.+?)(?:\n|Data)", text)
        if m:
            data.convenio = m.group(1).strip()
        m = re.search(r"Data de Finalização da Consulta:\s*(\d{2}/\d{2}/\d{4})", text)
        if m:
            data.data_consulta = m.group(1)
        obs = _extract_between(text, "Observação Adendo\n", ["Dr.", "Dra.", "CRM:", "Pág."])
        if obs:
            data.evolucao = obs.strip()
            cid, desc = _infer_cid_from_context(obs)
            if cid:
                data.cid_codigo = cid
                data.cid_descricao = desc
        data.parse_status = "partial"
        data.parse_notes = "Adendo de Internação"
        return data

    is_observacao = "Relatório de Observação" in text or "Observação Contato" in text
    if is_observacao:
        data.tipo_consulta = "Observação Contato"
        # Extract basic info from observation reports
        m = re.search(r"Nome:\s*(.+?)(?:\s{2,}|Nº)", text)
        if m:
            data.nome = m.group(1).strip()
        m = re.search(r"Nº Prontuário:\s*(\d+)", text)
        if m:
            data.prontuario = m.group(1)
        m = re.search(r"Convênio:\s*(.+?)(?:\n|Data)", text)
        if m:
            data.convenio = m.group(1).strip()
        m = re.search(r"Data de Finalização da Consulta:\s*(\d{2}/\d{2}/\d{4})", text)
        if m:
            data.data_consulta = m.group(1)
        # Try to extract observation content
        obs = _extract_between(text, "Observação Contato\n", ["Dr.", "Dra.", "CRM:"])
        if obs:
            data.evolucao = obs.strip()
            # Infer CID from observation text
            cid, desc = _infer_cid_from_context(obs)
            if cid:
                data.cid_codigo = cid
                data.cid_descricao = desc
        data.parse_status = "partial"
        data.parse_notes = "Documento tipo Observação Contato (não consulta)"
        return data

    # --- Cabeçalho ---
    m = re.search(r"Tipo:\s*(.+)", text)
    if m:
        data.tipo_consulta = m.group(1).strip()

    m = re.search(r"Nome:\s*(.+?)(?:\s{2,}|Nº)", text)
    if m:
        data.nome = m.group(1).strip()

    m = re.search(r"Nº Prontuário:\s*(\d+)", text)
    if m:
        data.prontuario = m.group(1)

    m = re.search(r"Data Nascimento:\s*(\d{2}/\d{2}/\d{4})\s*-\s*\((\d+)\s*anos?\)", text)
    if m:
        data.data_nascimento = m.group(1)
        data.idade = m.group(2)

    m = re.search(r"Convênio:\s*(.+?)(?:\n|Data)", text)
    if m:
        data.convenio = m.group(1).strip()

    m = re.search(r"Data de Finalização da Consulta:\s*(\d{2}/\d{2}/\d{4})", text)
    if m:
        data.data_consulta = m.group(1)

    # --- Diagnóstico ---
    m = re.search(r"Diagnóstico\n([A-Z]\d{2}(?:\.\d+)?)\s+(.+?)(?:\n)", text)
    if m:
        data.cid_codigo = m.group(1).strip()
        data.cid_descricao = m.group(2).strip()

    # --- Histórico / Sumário Clínico ---
    historico = _extract_between(
        text, "Histórico\n",
        ["Antecedentes", "Uro ", "Informações Adicionais"]
    )
    if historico:
        data.historico_resumo = historico

    # Infer CID from context if not found via regex
    if not data.cid_codigo:
        search_text = (historico or "") + "\n" + (data.evolucao or "")
        if search_text.strip():
            cid, desc = _infer_cid_from_context(search_text)
            if cid:
                data.cid_codigo = cid
                data.cid_descricao = desc
                notes.append(f"CID inferido do contexto: {cid}")

    # Estadiamento (TNM)
    m = re.search(r"[cp]T\d[a-d]?[cp]?N\d[a-c]?M\d[a-c]?", text)
    if m:
        data.estadiamento = m.group(0)

    # Gleason
    m = re.search(r"Gleason\s*(\d\s*\+\s*\d)", text)
    if m:
        data.gleason = m.group(1).replace(" ", "")

    # --- Antecedentes ---
    m = re.search(r"Antecedentes Pessoais(?:\s+Antecedentes Familiares)?\n(.+?)(?:\n\n|Diagnóstico\s+Parentesco)", text, re.DOTALL)
    if m:
        val = m.group(1).strip()
        if val and val not in ("", "Antecedentes Familiares"):
            data.antecedentes_pessoais = val

    # Antecedentes familiares (table)
    fam_section = _extract_between(
        text, "Diagnóstico Parentesco Idade\n",
        ["Informações Adicionais", "Etilismo", "Alergias"]
    )
    if fam_section:
        fam_list = []
        for line in fam_section.strip().split("\n"):
            parts = line.rsplit(None, 2)
            if len(parts) >= 3:
                fam_list.append({
                    "diagnostico": " ".join(parts[:-2]),
                    "parentesco": parts[-2],
                    "idade": parts[-1],
                })
            elif line.strip():
                fam_list.append({"diagnostico": line.strip()})
        if fam_list:
            data.antecedentes_familiares = json.dumps(fam_list, ensure_ascii=False)

    m = re.search(r"Ocupação / Histórico Social(?:\s+Histórico de Transfusões)?\n(.+?)(?:\n|Antecedentes)", text)
    if m:
        val = m.group(1).strip()
        # Remove "Histórico de Transfusões" part if on same line
        val = re.sub(r"\s+(?:nao|sim|Não|Sim)\s*$", "", val)
        if val:
            data.ocupacao = val

    # --- Hábitos ---
    m = re.search(r"Tabagismo\s+(Sim|Não|sim|não|SIM|NÃO)", text)
    if m:
        data.tabagismo = m.group(1).capitalize()

    m = re.search(r"Etilismo\s+(Sim|Não|sim|não|SIM|NÃO)", text)
    if m:
        data.etilismo = m.group(1).capitalize()

    # --- Alergias ---
    m = re.search(r"Nenhuma alergia registrada", text)
    if m:
        data.alergias = "Nenhuma"
    else:
        alergias_section = _extract_between(text, "Alergias\n", ["Medicamentos", "Evolução"])
        if alergias_section and "Classificação" not in alergias_section[:30]:
            data.alergias = alergias_section

    # --- Medicamentos ---
    m = re.search(r"Medicamentos em Uso\s+(Sim|Não|sim|não)", text)
    if m:
        data.medicamentos_em_uso = m.group(1).capitalize()
    else:
        med_section = _extract_between(text, "Medicamentos em Uso\n", ["Evolução", "ECOG"])
        if med_section:
            data.medicamentos_em_uso = med_section

    # --- Evolução ---
    evolucao = _extract_between(text, "Evolução\n", ["ECOG", "Karnofsky", "Dor no momento"])
    if evolucao:
        data.evolucao = evolucao

    # --- ECOG ---
    m = re.search(r"ECOG\n(\d)\s*-\s*(.+?)(?:\n)", text)
    if m:
        data.ecog = m.group(1)

    # --- Karnofsky ---
    m = re.search(r"Karnofsky\n(\d+)%", text)
    if m:
        data.karnofsky = m.group(1)

    # --- Sinais Vitais ---
    m = re.search(r"Peso:\s*([\d.,]+)", text)
    if m:
        try:
            data.peso = float(m.group(1).replace(",", "."))
        except ValueError:
            pass

    m = re.search(r"Altura:\s*([\d.,]+)", text)
    if m:
        try:
            data.altura = float(m.group(1).replace(",", "."))
        except ValueError:
            pass

    m = re.search(r"IMC:\s*([\d.,]+)", text)
    if m:
        try:
            data.imc = float(m.group(1).replace(",", "."))
        except ValueError:
            pass

    m = re.search(r"PAS:\s*([\d.,]+)", text)
    if m:
        data.pas = m.group(1)

    m = re.search(r"PAD:\s*([\d.,]+)", text)
    if m:
        data.pad = m.group(1)

    # --- Exames Lab ---
    lab_section = _extract_between(text, "Laboratório\n", ["Imagem", "Outros Exames", "Impressão"])
    if lab_section:
        exames = []
        for line in lab_section.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            # Pattern: MM/YYYY: exam value
            m = re.match(r"(\d{2}/\d{4}):\s*(.+)", line)
            if m:
                exames.append({"data": m.group(1), "resultado": m.group(2).strip()})
            elif exames:
                # Continuation of previous line
                exames[-1]["resultado"] += " " + line
        if exames:
            data.exames_lab = json.dumps(exames, ensure_ascii=False)

    # --- Exames Imagem ---
    img_section = _extract_between(text, "Imagem\n", ["Outros Exames", "Impressão", "Geral:"])
    if img_section:
        exames = []
        for line in img_section.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            m = re.match(r"(\d{2}/\d{4}):\s*(.+)", line)
            if m:
                exames.append({"data": m.group(1), "resultado": m.group(2).strip()})
            elif exames:
                exames[-1]["resultado"] += " " + line
        if exames:
            data.exames_imagem = json.dumps(exames, ensure_ascii=False)

    # --- Impressão ---
    impressao_section = _extract_between(
        text, "Impressão\n",
        ["Conduta", "Dr.", "Encaminhado"]
    )
    if impressao_section:
        # Remove repeated "Impressão" header
        impressao_section = re.sub(r"^Impressão\n?", "", impressao_section).strip()
        if impressao_section:
            data.impressao = impressao_section

    # --- Conduta ---
    conduta_section = _extract_between(
        text, "Conduta\n",
        ["Encaminhado para radioterapia", "Dr.", "CRM:"]
    )
    if conduta_section:
        data.conduta = conduta_section.strip()

    # Set parse status
    has_cid = bool(data.cid_codigo)
    has_historico = bool(data.historico_resumo)
    has_ecog = bool(data.ecog)
    has_evolucao = bool(data.evolucao)

    if has_cid and (has_historico or has_evolucao):
        data.parse_status = "success"
    elif has_cid or has_historico or has_ecog or has_evolucao:
        data.parse_status = "partial"
    else:
        data.parse_status = "error"
        notes.append("Nenhum campo crítico extraído")

    if notes:
        data.parse_notes = "; ".join(notes)

    return data


def parse_pdf(pdf_path: str, paciente_id: str | None = None) -> ClinicalData:
    """Pipeline completo: extrai texto e parseia com regex."""
    text = extract_pdf_text(pdf_path)
    data = parse_regex(text)
    data.pdf_path = pdf_path
    if paciente_id:
        data.paciente_id = paciente_id
    return data


def parse_all_pdfs(pdf_dir: str = "data/pdfs") -> list[ClinicalData]:
    """Parseia todos os PDFs do diretório."""
    results = []
    pdf_files = sorted(Path(pdf_dir).glob("*.pdf"))

    for pdf_file in pdf_files:
        # Extract paciente_id from filename (ID_Name_Date.pdf)
        m = re.match(r"(\d+)_", pdf_file.name)
        pid = m.group(1) if m else None

        try:
            data = parse_pdf(str(pdf_file), paciente_id=pid)
            results.append(data)
        except Exception as e:
            data = ClinicalData(
                paciente_id=pid,
                pdf_path=str(pdf_file),
                parse_status="error",
                parse_notes=str(e),
            )
            results.append(data)

    return results
