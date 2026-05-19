"""Patient detail page - full clinical view for a selected patient."""

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.data_layer import load_merged_df
from dashboard.components.patient_card import display_value, parse_json_field

# --- Guard clause: no patient selected ---
if "selected_patient_id" not in st.session_state:
    st.warning("Selecione um paciente na lista.")
    if st.button("Ir para Lista"):
        st.switch_page("dashboard/pages/patient_list.py")
    st.stop()

# --- Load patient data ---
patient_id = st.session_state["selected_patient_id"]
df = load_merged_df()
patient_rows = df[df["paciente_id"] == patient_id]

if patient_rows.empty:
    st.error("Paciente nao encontrado.")
    st.stop()

patient = patient_rows.iloc[0]

# --- Alert banners (ALERT-01, ALERT-02) ---
ecog_val = pd.to_numeric(patient.get("ecog"), errors="coerce")
if pd.notna(ecog_val) and ecog_val >= 3:
    st.warning(f"ECOG {int(ecog_val)} - Paciente com performance status comprometido")

parse_status = patient.get("parse_status")
extraction_status = patient.get("extraction_status")
if parse_status != "success" or extraction_status in ("PARTIAL", "ERROR"):
    st.warning("Dados incompletos - parse parcial ou falho")

# --- Header with back button ---
col_back, col_title = st.columns([1, 5])
with col_back:
    if st.button("Voltar para Lista"):
        st.switch_page("dashboard/pages/patient_list.py")
with col_title:
    st.header(display_value(patient["nome"], "Paciente"))

# --- Vitals metrics row (DET-03) - visible without scroll ---
v1, v2, v3, v4, v5, v6 = st.columns(6)

with v1:
    st.metric("ECOG", display_value(patient["ecog"]))
with v2:
    st.metric("Karnofsky", display_value(patient["karnofsky"]))
with v3:
    peso_val = display_value(patient["peso"])
    st.metric("Peso", f"{peso_val} kg" if peso_val != "--" else "--")
with v4:
    st.metric("IMC", display_value(patient["imc"]))
with v5:
    pas_val = display_value(patient["pas"])
    pad_val = display_value(patient["pad"])
    if pas_val != "--" or pad_val != "--":
        pa_display = f"{pas_val}/{pad_val}"
    else:
        pa_display = "--"
    st.metric("PA", pa_display)
with v6:
    altura_val = display_value(patient["altura"])
    st.metric("Altura", f"{altura_val} cm" if altura_val != "--" else "--")

st.divider()

# --- Two-column layout (DET-01) ---
col_left, col_right = st.columns(2)

# LEFT: Diagnostico
with col_left:
    st.subheader("Diagnostico")

    cid_code = display_value(patient["cid_codigo"])
    cid_desc = display_value(patient["cid_descricao"], "")
    if cid_code != "--":
        cid_display = f"{cid_code} - {cid_desc}" if cid_desc else cid_code
    else:
        cid_display = "--"
    st.markdown(f"**CID:** {cid_display}")
    st.markdown(f"**Estadiamento:** {display_value(patient['estadiamento'])}")
    st.markdown(f"**Gleason:** {display_value(patient['gleason'])}")
    st.markdown(f"**Tipo de consulta:** {display_value(patient['tipo_consulta'])}")
    st.markdown(f"**Data consulta:** {display_value(patient['data_consulta'])}")

    st.markdown("---")
    st.markdown("**Dados Demograficos**")
    st.markdown(f"**Idade:** {display_value(patient['idade'])}")
    st.markdown(f"**Data nascimento:** {display_value(patient['data_nascimento'])}")
    st.markdown(f"**Convenio:** {display_value(patient['convenio'])}")
    st.markdown(f"**Prontuario:** {display_value(patient['prontuario'])}")
    st.markdown(f"**Telefone:** {display_value(patient['telefone_celular'])}")
    st.markdown(f"**Email:** {display_value(patient['email'])}")

# RIGHT: Habitos e Antecedentes
with col_right:
    st.subheader("Habitos e Antecedentes")
    st.markdown(f"**Tabagismo:** {display_value(patient['tabagismo'])}")
    st.markdown(f"**Etilismo:** {display_value(patient['etilismo'])}")
    st.markdown(f"**Alergias:** {display_value(patient['alergias'])}")
    st.markdown(f"**Ocupacao:** {display_value(patient['ocupacao'])}")

    # Antecedentes pessoais
    ant_pessoais = display_value(patient["antecedentes_pessoais"], "")
    if ant_pessoais and len(ant_pessoais) > 100:
        with st.expander("Antecedentes Pessoais"):
            st.write(ant_pessoais)
    else:
        st.markdown(f"**Antecedentes Pessoais:** {ant_pessoais if ant_pessoais else '--'}")

    # Antecedentes familiares (JSON field)
    ant_fam_raw = patient["antecedentes_familiares"]
    ant_fam = parse_json_field(ant_fam_raw)
    if isinstance(ant_fam, dict) and ant_fam:
        with st.expander("Antecedentes Familiares"):
            for key, value in ant_fam.items():
                st.markdown(f"- **{key}:** {value}")
    elif isinstance(ant_fam, list) and ant_fam:
        with st.expander("Antecedentes Familiares"):
            for item in ant_fam:
                st.markdown(f"- {item}")
    else:
        # Could be a plain string
        ant_fam_str = display_value(ant_fam_raw)
        if ant_fam_str != "--" and len(ant_fam_str) > 100:
            with st.expander("Antecedentes Familiares"):
                st.write(ant_fam_str)
        else:
            st.markdown(f"**Antecedentes Familiares:** {ant_fam_str}")

st.divider()

# --- Medicamentos em uso (DET-04) ---
with st.expander("Medicamentos em Uso", expanded=True):
    meds = display_value(patient["medicamentos_em_uso"], "Nao disponivel")
    st.write(meds)

# --- Exames (DET-04) ---
exam_left, exam_right = st.columns(2)

with exam_left:
    with st.expander("Exames Laboratoriais"):
        lab_data = parse_json_field(patient["exames_lab"])
        if isinstance(lab_data, dict) and lab_data:
            for key, value in lab_data.items():
                st.markdown(f"- **{key}:** {value}")
        elif isinstance(lab_data, list) and lab_data:
            for item in lab_data:
                st.markdown(f"- {item}")
        else:
            lab_str = display_value(patient["exames_lab"], "Nao disponivel")
            st.write(lab_str)

with exam_right:
    with st.expander("Exames de Imagem"):
        img_data = parse_json_field(patient["exames_imagem"])
        if isinstance(img_data, dict) and img_data:
            for key, value in img_data.items():
                st.markdown(f"- **{key}:** {value}")
        elif isinstance(img_data, list) and img_data:
            for item in img_data:
                st.markdown(f"- {item}")
        else:
            img_str = display_value(patient["exames_imagem"], "Nao disponivel")
            st.write(img_str)

# --- Expandable long text fields (DET-02) ---
with st.expander("Historico Resumo"):
    st.write(display_value(patient["historico_resumo"], "Nao disponivel"))

with st.expander("Evolucao"):
    st.write(display_value(patient["evolucao"], "Nao disponivel"))

with st.expander("Impressao"):
    st.write(display_value(patient["impressao"], "Nao disponivel"))

with st.expander("Conduta"):
    st.write(display_value(patient["conduta"], "Nao disponivel"))

st.divider()

# --- PDF Download (DET-05) ---
pdf_path = patient["pdf_path"]
if pdf_path and not pd.isna(pdf_path):
    full_path = Path(__file__).resolve().parent.parent.parent / pdf_path
    if full_path.exists():
        with open(full_path, "rb") as f:
            st.download_button(
                label="Download PDF da Consulta",
                data=f.read(),
                file_name=full_path.name,
                mime="application/pdf",
            )
    else:
        st.info("PDF nao encontrado no disco.")
else:
    st.info("PDF nao disponivel para este paciente.")

# --- Parse status footer ---
parse_status = patient["parse_status"]
if parse_status and not pd.isna(parse_status):
    status_color = "green" if parse_status == "success" else "orange"
    st.caption(f"Parse status: :{status_color}[{display_value(patient['parse_status'])}]")
    parse_notes = patient["parse_notes"]
    if parse_notes and not pd.isna(parse_notes):
        st.caption(f"Notas: {parse_notes}")
