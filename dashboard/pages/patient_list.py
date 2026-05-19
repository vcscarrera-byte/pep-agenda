"""Patient list page - landing page of the dashboard."""

import pandas as pd
import streamlit as st

from dashboard.data_layer import load_merged_df, n_amostral
from dashboard.components.filters import apply_sidebar_filters
from dashboard.components.alerts import compute_alerts

st.header("Lista de Pacientes")

df = load_merged_df()

if df.empty:
    st.warning("Nenhum paciente extraido ainda. Execute a extracao primeiro.")
    st.code("python scripts/run_extraction.py extract --limit 5")
    st.stop()

# --- Metrics with N amostral (DATA-03) ---
total = len(df)
with_cid = int(df["cid_codigo"].notna().sum())
with_ecog = int(df["ecog"].notna().sum())
with_staging = int(df["estadiamento"].notna().sum())
with_convenio = int(df["convenio"].notna().sum())
with_pdf = int(df["pdf_path"].notna().sum())

# Alert counts (ALERT-03)
alerted_df = compute_alerts(df)
ecog_alerts = int(alerted_df["alert_ecog"].sum())
incomplete_alerts = int(alerted_df["alert_incomplete"].sum())

col1, col2, col3, col4, col5, col6, col7 = st.columns(7)
col1.metric("Total Pacientes", total)
col2.metric("Com CID", with_cid, help=n_amostral(with_cid, total))
col3.metric("Com ECOG", with_ecog, help=n_amostral(with_ecog, total))
col4.metric("Com Estadiamento", with_staging, help=n_amostral(with_staging, total))
col5.metric("Com PDF", with_pdf, help=n_amostral(with_pdf, total))
col6.metric("ECOG>=3", ecog_alerts, help=n_amostral(ecog_alerts, total))
col7.metric("Dados Incompletos", incomplete_alerts, help=n_amostral(incomplete_alerts, total))

# --- Sidebar Filters (FILT-01 through FILT-05) ---
filtered_df = apply_sidebar_filters(df)
filtered_df = compute_alerts(filtered_df)

st.markdown(f"**{len(filtered_df)}** pacientes encontrados")

# --- Alert flag column (ALERT-01, ALERT-02) ---
def _alert_label(row):
    flags = []
    if row.get("alert_ecog"):
        flags.append("ECOG")
    if row.get("alert_incomplete"):
        flags.append("Incompleto")
    return ", ".join(flags) if flags else ""

filtered_df["alertas"] = filtered_df.apply(_alert_label, axis=1)

# --- Patient Table with clinical columns and row selection (LIST-01, LIST-02, LIST-03) ---
display_cols = ["nome", "cid_codigo", "estadiamento", "ecog", "convenio", "data_consulta", "alertas"]
available = [c for c in display_cols if c in filtered_df.columns]
display_df = filtered_df[available].reset_index(drop=True)

event = st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True,
    height=500,
    on_select="rerun",
    selection_mode="single-row",
    column_config={
        "nome": st.column_config.TextColumn("Nome", width="large"),
        "cid_codigo": st.column_config.TextColumn("CID"),
        "estadiamento": st.column_config.TextColumn("Estadiamento"),
        "ecog": st.column_config.TextColumn("ECOG"),
        "convenio": st.column_config.TextColumn("Convenio"),
        "data_consulta": st.column_config.TextColumn("Data Consulta"),
        "alertas": st.column_config.TextColumn("Alertas"),
    },
)

# --- Row selection navigation (LIST-03) ---
if event.selection.rows:
    selected_idx = event.selection.rows[0]
    # Use filtered_df (not display_df) to access paciente_id
    patient_row = filtered_df.reset_index(drop=True).iloc[selected_idx]
    st.session_state["selected_patient_id"] = patient_row["paciente_id"]
    st.switch_page("dashboard/pages/patient_detail.py")
