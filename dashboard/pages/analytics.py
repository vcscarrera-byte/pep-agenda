"""Analytics page - population-level clinical distribution charts.

Renders metrics row, 5 Plotly distribution charts (CID, ECOG, Convenio,
Staging, Gleason), and responds to sidebar filter changes.
"""

import streamlit as st

from dashboard.data_layer import load_merged_df
from dashboard.components.filters import apply_sidebar_filters
from dashboard.components.charts import (
    render_metrics_row,
    chart_cid_distribution,
    chart_ecog_distribution,
    chart_staging_by_cid,
    chart_gleason_distribution,
    chart_convenio_distribution,
)

# ------------------------------------------------------------------
# Header
# ------------------------------------------------------------------

st.header("Analytics")

# ------------------------------------------------------------------
# Data pipeline: load + filter
# ------------------------------------------------------------------

df = load_merged_df()

if df.empty:
    st.warning("Nenhum paciente extraido ainda. Execute a extracao primeiro.")
    st.stop()

filtered_df = apply_sidebar_filters(df)

# ------------------------------------------------------------------
# Metrics row (ANAL-03)
# ------------------------------------------------------------------

render_metrics_row(filtered_df)
st.divider()

# ------------------------------------------------------------------
# Charts Row 1: CID (left) + ECOG (right) — ANAL-01, ANAL-02
# ------------------------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    fig_cid = chart_cid_distribution(filtered_df)
    if fig_cid is not None:
        st.plotly_chart(fig_cid, use_container_width=True)
    else:
        st.info("Sem dados de CID para exibir.")

with col2:
    fig_ecog = chart_ecog_distribution(filtered_df)
    if fig_ecog is not None:
        st.plotly_chart(fig_ecog, use_container_width=True)
    else:
        st.info("Sem dados de ECOG para exibir.")

# ------------------------------------------------------------------
# Charts Row 2: Convenio (left) + Staging (right) — ANAL-06, ANAL-04
# ------------------------------------------------------------------

col3, col4 = st.columns(2)

with col3:
    fig_convenio = chart_convenio_distribution(filtered_df)
    if fig_convenio is not None:
        st.plotly_chart(fig_convenio, use_container_width=True)
    else:
        st.info("Sem dados de convenio para exibir.")

with col4:
    fig_staging = chart_staging_by_cid(filtered_df)
    if fig_staging is not None:
        st.plotly_chart(fig_staging, use_container_width=True)
    else:
        st.info("Sem dados de estadiamento para exibir.")

# ------------------------------------------------------------------
# Gleason section — ANAL-05 (full width, conditional on C61)
# ------------------------------------------------------------------

if "cid_codigo" in filtered_df.columns:
    c61_df = filtered_df[filtered_df["cid_codigo"] == "C61"]

    if len(c61_df) > 0:
        if "gleason" in c61_df.columns and c61_df["gleason"].notna().any():
            st.subheader("Distribuicao de Gleason (CID C61 - Prostata)")
            fig_gleason = chart_gleason_distribution(c61_df)
            if fig_gleason is not None:
                st.plotly_chart(fig_gleason, use_container_width=True)
            else:
                st.info(
                    "Pacientes com CID C61 encontrados, mas sem dados de Gleason."
                )
        else:
            st.info(
                "Pacientes com CID C61 encontrados, mas sem dados de Gleason."
            )
    else:
        st.info(
            "Filtre para CID C61 para ver distribuicao de Gleason, "
            "ou remova filtros ativos."
        )
