"""Shared sidebar filters for patient list and other pages."""

import pandas as pd
import streamlit as st


def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filter widgets and return filtered DataFrame.

    Filter options are computed from the ORIGINAL unfiltered df to avoid
    cascading option reduction (users always see the full set of choices).
    """
    original_df = df

    # --- Name search (FILT-05) ---
    nome_filter = st.sidebar.text_input("Buscar por nome", key="filter_nome")
    if nome_filter:
        df = df[df["nome"].str.contains(nome_filter, case=False, na=False)]

    # --- CID multiselect (FILT-01) ---
    cid_codes = original_df["cid_codigo"].dropna().unique()
    cid_descs = original_df["cid_descricao"].dropna()
    # Build mapping: "CODE - Description" -> CODE
    cid_mapping = {}
    for _, row in original_df[["cid_codigo", "cid_descricao"]].dropna(subset=["cid_codigo"]).drop_duplicates("cid_codigo").iterrows():
        code = row["cid_codigo"]
        desc = row["cid_descricao"] if pd.notna(row["cid_descricao"]) else ""
        label = f"{code} - {desc}" if desc else str(code)
        cid_mapping[label] = code
    cid_options = sorted(cid_mapping.keys())
    selected_cid_labels = st.sidebar.multiselect("CID", cid_options, key="filter_cid")
    if selected_cid_labels:
        selected_codes = [cid_mapping[label] for label in selected_cid_labels]
        df = df[df["cid_codigo"].isin(selected_codes)]

    # --- Convenio multiselect (FILT-02) ---
    convenio_options = sorted(original_df["convenio"].dropna().unique())
    selected_convenio = st.sidebar.multiselect("Convenio", convenio_options, key="filter_convenio")
    if selected_convenio:
        df = df[df["convenio"].isin(selected_convenio)]

    # --- ECOG multiselect (FILT-03) ---
    ecog_options = sorted(
        original_df["ecog"].dropna().unique(),
        key=lambda x: int(x) if str(x).isdigit() else 999,
    )
    selected_ecog = st.sidebar.multiselect("ECOG", ecog_options, key="filter_ecog")
    if selected_ecog:
        df = df[df["ecog"].isin(selected_ecog)]

    # --- Estadiamento multiselect (FILT-04) ---
    estadiamento_options = sorted(original_df["estadiamento"].dropna().unique())
    selected_estadiamento = st.sidebar.multiselect(
        "Estadiamento", estadiamento_options, key="filter_estadiamento"
    )
    if selected_estadiamento:
        df = df[df["estadiamento"].isin(selected_estadiamento)]

    return df
