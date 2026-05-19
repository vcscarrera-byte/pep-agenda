"""Plotly chart builder functions for clinical population analytics.

Each function takes a pd.DataFrame and returns a Plotly Figure or None.
None is returned when there is no data for the chart (empty/all-NaN columns).
All chart titles include N amostral for data transparency.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.data_layer import n_amostral


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------

def top_n_with_outros(series: pd.Series, n: int = 10) -> pd.DataFrame:
    """Return top N value_counts with remaining grouped as 'Outros'.

    Parameters
    ----------
    series : pd.Series
        Categorical series to count.
    n : int
        Number of top categories to keep.

    Returns
    -------
    pd.DataFrame
        Two columns: [category_name, 'Pacientes'].
        If unique values <= n, returns all without 'Outros' row.
    """
    counts = series.dropna().value_counts()
    if len(counts) == 0:
        col_name = series.name if series.name else "Categoria"
        return pd.DataFrame(columns=[col_name, "Pacientes"])

    col_name = series.name if series.name else "Categoria"

    if len(counts) <= n:
        result = counts.reset_index()
        result.columns = [col_name, "Pacientes"]
        return result

    top = counts.head(n)
    outros = counts.iloc[n:].sum()
    top_df = top.reset_index()
    top_df.columns = [col_name, "Pacientes"]
    outros_row = pd.DataFrame({col_name: ["Outros"], "Pacientes": [outros]})
    return pd.concat([top_df, outros_row], ignore_index=True)


# ------------------------------------------------------------------
# Metrics row (ANAL-03)
# ------------------------------------------------------------------

def render_metrics_row(df: pd.DataFrame) -> None:
    """Render a row of 5 st.metric widgets with N amostral help tooltips.

    Metrics: Total Pacientes, Com CID, Com Estadiamento, Com ECOG, Taxa de Parse.
    """
    total = len(df)

    with_cid = int(df["cid_codigo"].notna().sum()) if "cid_codigo" in df.columns else 0
    with_staging = int(df["estadiamento"].notna().sum()) if "estadiamento" in df.columns else 0
    with_ecog = int(df["ecog"].notna().sum()) if "ecog" in df.columns else 0

    if "parse_status" in df.columns and total > 0:
        parse_success = int((df["parse_status"] == "success").sum())
        parse_rate = f"{parse_success / total * 100:.1f}%"
    else:
        parse_success = 0
        parse_rate = "0.0%" if total > 0 else "--"

    cols = st.columns(5)
    with cols[0]:
        st.metric("Total Pacientes", total, help=n_amostral(total, total))
    with cols[1]:
        st.metric("Com CID", with_cid, help=n_amostral(with_cid, total))
    with cols[2]:
        st.metric("Com Estadiamento", with_staging, help=n_amostral(with_staging, total))
    with cols[3]:
        st.metric("Com ECOG", with_ecog, help=n_amostral(with_ecog, total))
    with cols[4]:
        st.metric("Taxa de Parse", parse_rate, help=n_amostral(parse_success, total))


# ------------------------------------------------------------------
# Chart: CID distribution (ANAL-01)
# ------------------------------------------------------------------

def chart_cid_distribution(df: pd.DataFrame):
    """Bar chart of CID code distribution (top 15 + Outros).

    Returns a Plotly Figure or None if no CID data.
    """
    if "cid_codigo" not in df.columns:
        return None

    cid_series = df["cid_codigo"].dropna()
    if len(cid_series) == 0:
        return None

    data = top_n_with_outros(cid_series.rename("CID"), n=15)
    n_with_cid = len(cid_series)
    total = len(df)

    fig = px.bar(
        data, x="CID", y="Pacientes",
        title=f"Distribuicao de CID ({n_amostral(n_with_cid, total)})",
        text="Pacientes",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        xaxis_tickangle=-45,
        margin=dict(t=60, b=40),
    )
    return fig


# ------------------------------------------------------------------
# Chart: ECOG distribution (ANAL-02)
# ------------------------------------------------------------------

def chart_ecog_distribution(df: pd.DataFrame):
    """Bar chart of ECOG distribution sorted by natural 0-4 order.

    Uses RdYlGn_r color scale (red = high ECOG = worse prognosis).
    Returns a Plotly Figure or None if no ECOG data.
    """
    if "ecog" not in df.columns:
        return None

    ecog_series = df["ecog"].dropna()
    if len(ecog_series) == 0:
        return None

    counts = ecog_series.value_counts()
    # Sort by natural numeric order (0, 1, 2, 3, 4)
    counts = counts.sort_index(key=lambda x: pd.to_numeric(x, errors="coerce").fillna(999))
    data = counts.reset_index()
    data.columns = ["ECOG", "Pacientes"]

    n_with_ecog = len(ecog_series)
    total = len(df)

    fig = px.bar(
        data, x="ECOG", y="Pacientes",
        title=f"Distribuicao de ECOG ({n_amostral(n_with_ecog, total)})",
        text="Pacientes",
        color="ECOG",
        color_discrete_sequence=px.colors.diverging.RdYlGn_r,
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        showlegend=False,
        margin=dict(t=60, b=40),
    )
    return fig


# ------------------------------------------------------------------
# Chart: Staging by CID (ANAL-04)
# ------------------------------------------------------------------

def chart_staging_by_cid(df: pd.DataFrame):
    """Grouped bar chart of staging distribution by CID.

    Returns a Plotly Figure or None if no staging data.
    Note: Only ~11.5% of records have staging information.
    """
    if "estadiamento" not in df.columns or "cid_codigo" not in df.columns:
        return None

    filtered = df[df["estadiamento"].notna() & df["cid_codigo"].notna()]
    if len(filtered) == 0:
        return None

    grouped = (
        filtered.groupby(["estadiamento", "cid_codigo"])
        .size()
        .reset_index(name="count")
    )

    n_with_staging = len(filtered)
    total = len(df)

    fig = px.bar(
        grouped, x="estadiamento", y="count", color="cid_codigo",
        title=(
            f"Estadiamento por CID ({n_amostral(n_with_staging, total)}) "
            f"- apenas {n_with_staging / total * 100:.1f}% dos registros"
            if total > 0
            else f"Estadiamento por CID ({n_amostral(n_with_staging, total)})"
        ),
        barmode="group",
        labels={"estadiamento": "Estadiamento", "count": "Pacientes", "cid_codigo": "CID"},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(margin=dict(t=60, b=40))
    return fig


# ------------------------------------------------------------------
# Chart: Gleason distribution (ANAL-05)
# ------------------------------------------------------------------

def chart_gleason_distribution(df: pd.DataFrame):
    """Bar chart of Gleason score distribution.

    Expects a pre-filtered DataFrame (e.g. C61 patients).
    Cleans whitespace/newlines from gleason values and orders clinically.
    Returns a Plotly Figure or None if no Gleason data.
    """
    if "gleason" not in df.columns:
        return None

    gleason_clean = df["gleason"].dropna().str.replace(r"\s+", "", regex=True)
    if len(gleason_clean) == 0:
        return None

    # Clinical order for Gleason scores
    clinical_order = ["3+3", "3+4", "3+5", "4+3", "4+4", "4+5", "5+4", "5+5"]

    counts = gleason_clean.value_counts()
    data = counts.reset_index()
    data.columns = ["Gleason", "Pacientes"]

    n_with_gleason = len(gleason_clean)
    total = len(df)

    fig = px.bar(
        data, x="Gleason", y="Pacientes",
        title=f"Distribuicao de Gleason ({n_amostral(n_with_gleason, total)})",
        text="Pacientes",
        category_orders={"Gleason": clinical_order},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(margin=dict(t=60, b=40))
    return fig


# ------------------------------------------------------------------
# Chart: Convenio distribution (ANAL-06)
# ------------------------------------------------------------------

def chart_convenio_distribution(df: pd.DataFrame):
    """Bar chart of insurance (convenio) distribution (top 10 + Outros).

    Returns a Plotly Figure or None if no convenio data.
    """
    if "convenio" not in df.columns:
        return None

    convenio_series = df["convenio"].dropna()
    if len(convenio_series) == 0:
        return None

    data = top_n_with_outros(convenio_series.rename("Convenio"), n=10)
    n_with_convenio = len(convenio_series)
    total = len(df)

    fig = px.bar(
        data, x="Convenio", y="Pacientes",
        title=f"Distribuicao de Convenio ({n_amostral(n_with_convenio, total)})",
        text="Pacientes",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        xaxis_tickangle=-45,
        margin=dict(t=60, b=40),
    )
    return fig
