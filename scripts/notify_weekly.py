"""Relatório semanal de pacientes extraídos do PEP.

Envia resumo via Telegram, WhatsApp e Email.
Uso: python scripts/notify_weekly.py [--days N]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse
from datetime import datetime, timedelta

from sqlalchemy import text

from core.database import get_engine
from notifications.email_sender import send_email
from notifications.telegram import send_telegram
from notifications.whatsapp import send_whatsapp


def _query_pacientes(days: int):
    engine = get_engine()
    cutoff = datetime.now() - timedelta(days=days)
    query = text("""
        SELECT
            p.nome,
            p.data_ultima_consulta,
            p.extraction_status,
            cd.cid_codigo,
            cd.cid_descricao,
            cd.estadiamento,
            cd.ecog,
            cd.convenio
        FROM patients p
        LEFT JOIN clinical_data cd ON p.paciente_id = cd.paciente_id
        WHERE p.extracted_at >= :cutoff
        ORDER BY p.data_ultima_consulta DESC
    """)
    with engine.connect() as conn:
        return conn.execute(query, {"cutoff": cutoff}).fetchall()


def _format_report(pacientes, days: int) -> tuple[str, str]:
    """Retorna (mensagem_curta, mensagem_completa)."""
    hoje = datetime.now().strftime("%d/%m/%Y")
    inicio = (datetime.now() - timedelta(days=days)).strftime("%d/%m/%Y")
    total = len(pacientes)
    ok = sum(1 for p in pacientes if p.extraction_status == "success")
    parciais = total - ok

    header = (
        f"Relatorio Semanal PEP — {hoje}\n"
        f"Periodo: {inicio} a {hoje}\n"
        f"Total extraidos: {total} pacientes"
        + (f" ({parciais} parciais)" if parciais else "")
        + "\n"
    )

    if total == 0:
        return header + "\nNenhum paciente extraido no periodo.", header

    linhas = [header, "Pacientes:\n"]
    for i, p in enumerate(pacientes, 1):
        nome = (p.nome or "—")[:35]
        data = p.data_ultima_consulta or "—"
        cid = p.cid_codigo or ""
        descr = (p.cid_descricao or "")[:20]
        cid_str = f"{cid} {descr}".strip() if cid else "sem CID"
        est = p.estadiamento or "—"
        ecog = f"ECOG {p.ecog}" if p.ecog else "—"
        conv = (p.convenio or "—")[:20]
        status_tag = "" if p.extraction_status == "success" else " [parcial]"
        linhas.append(f"{i}. {nome} | {data} | {cid_str} | Est:{est} | {ecog} | {conv}{status_tag}")

    full = "\n".join(linhas)

    # Versão curta para WhatsApp (sem lista completa se > 20 pacientes)
    if total <= 20:
        short = full
    else:
        short = header + f"\n(Lista completa enviada por email — {total} pacientes)"

    return short, full


def run(days: int = 7) -> None:
    print(f"[notify_weekly] Consultando pacientes extraidos nos ultimos {days} dias...")
    pacientes = _query_pacientes(days)
    short_msg, full_msg = _format_report(pacientes, days)

    print("\n--- RELATÓRIO ---")
    print(full_msg)
    print("-----------------\n")

    results = {}

    ok = send_telegram(full_msg)
    results["Telegram"] = "OK" if ok else "FALHOU"

    ok = send_whatsapp(short_msg)
    results["WhatsApp"] = "OK" if ok else "FALHOU ou não configurado"

    subject = f"PEP — {len(pacientes)} pacientes — {datetime.now().strftime('%d/%m/%Y')}"
    ok = send_email(subject, full_msg)
    results["Email"] = "OK" if ok else "FALHOU ou não configurado"

    print("[notify_weekly] Canais:")
    for canal, status in results.items():
        print(f"  {canal}: {status}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7, help="Janela de dias (default: 7)")
    args = parser.parse_args()
    run(days=args.days)
