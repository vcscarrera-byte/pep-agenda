# Phase 3: Analytics - Research

**Researched:** 2026-03-30
**Domain:** Plotly interactive charts in Streamlit for clinical population analytics
**Confidence:** HIGH

## Summary

Phase 3 transforms the analytics stub into a fully functional population analytics page with Plotly interactive charts. The data foundation (Phase 1) and clinical views (Phase 2) are complete, providing a clean `load_merged_df()` function, sidebar filters via `apply_sidebar_filters()`, and display helpers. The analytics page needs to consume the same filtered DataFrame and render 5 chart types plus a metrics row.

The actual data profile is well-suited for this phase: 901 patients, 851 clinical records, 771 with CID codes (90.6%), 732 with ECOG (86%), 850 with convenio (99.9%), but only 98 with staging (11.5%) and 298 with Gleason (35%). This uneven completeness means every chart MUST display N amostral prominently. The CID distribution is heavily skewed toward C61 (prostate, 440/771 = 57%), which validates the ANAL-05 requirement for a Gleason-specific chart filtered to C61.

**Primary recommendation:** Use plotly.express for all charts (concise API, built-in hover tooltips, consistent theming), render via `st.plotly_chart(fig, use_container_width=True)`, reuse `apply_sidebar_filters()` from Phase 2 so analytics respect active filters, and build all chart functions in a new `dashboard/components/charts.py` module.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ANAL-01 | Grafico de distribuicao de CIDs (bar chart com Plotly) | px.bar on cid_codigo value_counts; 771/851 records have CID; top 10 truncation recommended (33 unique CIDs) |
| ANAL-02 | Grafico de distribuicao de ECOG (bar chart) | px.bar on ecog value_counts; 732/851 records; 5 discrete values (0-4), natural order |
| ANAL-03 | Metricas clinicas no topo: total, com CID, com estadiamento, com ECOG, taxa de parse | st.columns(5) + st.metric; data completeness: CID 90.6%, staging 11.5%, ECOG 86%, parse success 89.2% |
| ANAL-04 | Distribuicao de estadiamento por CID (grouped bar chart) | px.bar with color=cid_codigo grouped by estadiamento; only 98 records have staging - chart will be sparse; group by CID chapter to reduce noise |
| ANAL-05 | Distribuicao de Gleason filtrado para CID C61 (prostata) | px.bar on gleason value_counts filtered to cid_codigo=='C61'; 285 records with Gleason in C61 patients; natural Gleason ordering (3+3 to 5+5) |
| ANAL-06 | Distribuicao de convenios | px.bar or px.pie on convenio value_counts; 850/851 records; 15+ unique values; top 10 + "Outros" grouping recommended |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| plotly | 5.24.1 (installed) | Interactive charts | Already installed; compatible with Streamlit 1.45.1; `st.plotly_chart` requires plotly>=4.0 |
| streamlit | 1.45.1 (installed) | Dashboard framework | Already installed; st.plotly_chart, st.metric, st.columns all available |
| pandas | (installed) | DataFrame manipulation | Already in use via data_layer.py; value_counts(), groupby() for chart data |

### Decision: Plotly 5.24.1 vs 6.6.0

**Use 5.24.1 (already installed).** Plotly 6.x is available (latest 6.6.0) but introduces breaking changes (Narwhals backend, new import paths). Since 5.24.1 is already installed and working with Streamlit 1.45.1, upgrading adds risk with zero benefit for the chart types needed (bar, pie, histogram). The `plotly.express` API is identical between 5.x and 6.x for these basic chart types.

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| plotly.express | (part of plotly) | Concise chart API | All charts - px.bar, px.pie, px.histogram |
| plotly.graph_objects | (part of plotly) | Low-level chart control | Only if px cannot achieve a specific layout |

**Installation:**
```bash
# plotly already installed - just add to requirements.txt
echo "plotly>=5.20" >> requirements.txt
```

**No new packages to install.** Plotly 5.24.1 is already in the environment. Only action needed: add `plotly>=5.20` to `requirements.txt` for reproducibility.

## Architecture Patterns

### Recommended File Structure
```
dashboard/
  components/
    charts.py          # NEW: Plotly chart builder functions
    filters.py         # EXISTS: Sidebar filters (reuse as-is)
    patient_card.py    # EXISTS: Display helpers (reuse display_value)
  pages/
    analytics.py       # REPLACE: Stub -> full analytics page
```

### Pattern 1: Chart Builder Functions in charts.py
**What:** Each chart is a pure function that takes a DataFrame and returns a Plotly Figure. The page calls these functions and renders with `st.plotly_chart()`.
**When to use:** All charts in this phase.
**Why:** Separates data transformation from rendering. Charts can be unit-tested without Streamlit. Consistent with the existing component pattern (filters.py, patient_card.py).

```python
import plotly.express as px
import pandas as pd

def chart_cid_distribution(df: pd.DataFrame) -> px.bar:
    """Bar chart of CID code distribution. Returns Plotly Figure."""
    cid_counts = df["cid_codigo"].dropna().value_counts().head(15).reset_index()
    cid_counts.columns = ["CID", "Pacientes"]
    n_with_cid = df["cid_codigo"].notna().sum()
    n_total = len(df)

    fig = px.bar(
        cid_counts, x="CID", y="Pacientes",
        title=f"Distribuicao de CID (N={n_with_cid}/{n_total})",
        text="Pacientes",
    )
    fig.update_layout(xaxis_tickangle=-45)
    return fig
```

### Pattern 2: Metrics Row with st.metric
**What:** Top-of-page metrics using st.columns + st.metric with N amostral in help tooltip.
**When to use:** ANAL-03 metrics row.

```python
def render_metrics_row(df: pd.DataFrame):
    total = len(df)
    with_cid = df["cid_codigo"].notna().sum()
    with_staging = df["estadiamento"].notna().sum()
    with_ecog = df["ecog"].notna().sum()
    parse_ok = (df["parse_status"] == "success").sum()

    cols = st.columns(5)
    cols[0].metric("Total Pacientes", total)
    cols[1].metric("Com CID", with_cid, help=f"N={with_cid}/{total}")
    cols[2].metric("Com Estadiamento", with_staging, help=f"N={with_staging}/{total}")
    cols[3].metric("Com ECOG", with_ecog, help=f"N={with_ecog}/{total}")
    cols[4].metric("Taxa de Parse", f"{parse_ok/total*100:.0f}%", help=f"N={parse_ok}/{total}")
```

### Pattern 3: Filter-Aware Analytics
**What:** Analytics page imports `apply_sidebar_filters` and operates on the filtered DataFrame, so charts update when filters change.
**When to use:** The analytics page.
**Why:** Consistency with patient list behavior. User filters CID to C61 in sidebar, charts update to show only prostate patients.

```python
from dashboard.data_layer import load_merged_df
from dashboard.components.filters import apply_sidebar_filters

df = load_merged_df()
filtered_df = apply_sidebar_filters(df)
# All charts use filtered_df
```

### Pattern 4: Conditional Gleason Chart
**What:** Gleason chart appears only when C61 patients exist in the filtered dataset.
**When to use:** ANAL-05.

```python
c61_df = filtered_df[filtered_df["cid_codigo"] == "C61"]
if len(c61_df) > 0 and c61_df["gleason"].notna().any():
    fig = chart_gleason_distribution(c61_df)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Distribuicao de Gleason disponivel apenas para pacientes com CID C61.")
```

### Anti-Patterns to Avoid
- **Building charts inside the page function:** Makes the page file enormous and untestable. Use charts.py.
- **Hardcoding N values:** Always compute from the actual filtered DataFrame, never from constants.
- **Using st.bar_chart instead of Plotly:** Streamlit's native charts lack hover tooltips, annotations, and interactivity. Plotly is required by the spec.
- **Forgetting to handle empty DataFrames:** After filtering, any chart data could be empty. Always check before creating figures.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Bar charts | Custom matplotlib/HTML | `plotly.express.bar()` | Interactive, hover tooltips, responsive, works with st.plotly_chart |
| Chart theming | Manual color/font settings | `st.plotly_chart(fig, theme="streamlit")` | Auto-matches Streamlit theme (default behavior) |
| Gleason ordering | Custom sort logic | Explicit category_orders in px.bar | Plotly supports ordered categoricals natively |
| Top-N grouping | Manual DataFrame slicing | `value_counts().head(N)` + "Outros" row | pandas handles this cleanly |

## Common Pitfalls

### Pitfall 1: Empty Charts After Filtering
**What goes wrong:** User applies narrow filter (e.g., single rare CID), chart receives empty DataFrame, Plotly throws error or shows blank.
**Why it happens:** `value_counts()` on empty Series returns empty DataFrame; `px.bar()` on empty data renders invisible chart.
**How to avoid:** Guard every chart with `if len(data) > 0:` before creating figure. Show `st.info("Sem dados...")` as fallback.
**Warning signs:** Blank chart area with no error message.

### Pitfall 2: Gleason String Ordering
**What goes wrong:** Gleason scores sort lexicographically ("3+3", "3+4", "3+5", "4+3", "4+4", "4+5", "5+4", "5+5") which is correct, but the data contains a dirty value "4\n+4" (newline in string).
**Why it happens:** PDF parsing extracted a newline character inside the Gleason field.
**How to avoid:** Strip whitespace/newlines from Gleason values before charting: `df["gleason"].str.replace(r'\s+', '', regex=True)` or clean in the chart function.
**Warning signs:** Extra bar with unexpected label in Gleason chart.

### Pitfall 3: Staging Data is Sparse (11.5%)
**What goes wrong:** Staging distribution chart (ANAL-04) looks misleadingly sparse with only 98/851 records.
**Why it happens:** Only 11.5% of clinical records have staging parsed. The chart could imply most patients lack staging, when in reality many may have staging recorded differently.
**How to avoid:** Prominently display N amostral on the staging chart. Consider adding a note: "Apenas pacientes com estadiamento registrado no PDF".
**Warning signs:** User misinterprets sparse chart as data quality problem rather than parse limitation.

### Pitfall 4: Too Many Categories in Bar Charts
**What goes wrong:** CID has 33 unique values, convenio has 15+, staging has many TNM variants. Showing all creates unreadable charts.
**Why it happens:** Plotting raw value_counts without truncation.
**How to avoid:** Top 10-15 categories + "Outros" grouping. For staging, consider grouping by stage group (I, II, III, IV) rather than full TNM string.
**Warning signs:** X-axis labels overlapping and unreadable.

### Pitfall 5: Sidebar Filters Conflicting with Analytics-Specific Filters
**What goes wrong:** Sidebar filter reduces data, then analytics page tries to show Gleason only for C61, resulting in confusing double-filtering.
**Why it happens:** User may have filtered to CID=C67 in sidebar, then Gleason chart shows "no data" without clear explanation.
**How to avoid:** When Gleason chart is empty due to sidebar filtering excluding C61, show clear message: "Filtre para CID C61 para ver distribuicao de Gleason."

## Code Examples

### Complete Analytics Page Structure
```python
"""Analytics page - population distribution charts."""
import streamlit as st
from dashboard.data_layer import load_merged_df, n_amostral
from dashboard.components.filters import apply_sidebar_filters
from dashboard.components.charts import (
    chart_cid_distribution,
    chart_ecog_distribution,
    chart_staging_by_cid,
    chart_gleason_distribution,
    chart_convenio_distribution,
)

st.header("Analytics")

df = load_merged_df()
filtered_df = apply_sidebar_filters(df)

# ANAL-03: Metrics row
render_metrics_row(filtered_df)

st.divider()

# Charts in 2-column layout
col1, col2 = st.columns(2)

with col1:
    # ANAL-01: CID distribution
    fig_cid = chart_cid_distribution(filtered_df)
    st.plotly_chart(fig_cid, use_container_width=True)

with col2:
    # ANAL-02: ECOG distribution
    fig_ecog = chart_ecog_distribution(filtered_df)
    st.plotly_chart(fig_ecog, use_container_width=True)

col3, col4 = st.columns(2)

with col3:
    # ANAL-06: Convenio distribution
    fig_conv = chart_convenio_distribution(filtered_df)
    st.plotly_chart(fig_conv, use_container_width=True)

with col4:
    # ANAL-04: Staging by CID
    fig_staging = chart_staging_by_cid(filtered_df)
    if fig_staging:
        st.plotly_chart(fig_staging, use_container_width=True)

# ANAL-05: Gleason (C61 only)
c61_df = filtered_df[filtered_df["cid_codigo"] == "C61"]
if len(c61_df) > 0 and c61_df["gleason"].notna().any():
    st.subheader("Distribuicao de Gleason (CID C61 - Prostata)")
    fig_gleason = chart_gleason_distribution(c61_df)
    st.plotly_chart(fig_gleason, use_container_width=True)
```

### Chart Function: ECOG Distribution
```python
def chart_ecog_distribution(df: pd.DataFrame):
    """ECOG performance status distribution bar chart."""
    ecog_data = df["ecog"].dropna()
    if ecog_data.empty:
        return None

    counts = ecog_data.value_counts().sort_index().reset_index()
    counts.columns = ["ECOG", "Pacientes"]
    n = len(ecog_data)
    n_total = len(df)

    fig = px.bar(
        counts, x="ECOG", y="Pacientes",
        title=f"Distribuicao de ECOG ({n_amostral(n, n_total)})",
        text="Pacientes",
        color="ECOG",
        color_discrete_sequence=px.colors.sequential.RdYlGn_r,
    )
    fig.update_layout(showlegend=False)
    return fig
```

### Chart Function: Gleason with Cleaned Values
```python
def chart_gleason_distribution(df: pd.DataFrame):
    """Gleason score distribution for prostate cancer patients."""
    gleason = df["gleason"].dropna().str.replace(r'\s+', '', regex=True)
    if gleason.empty:
        return None

    # Define clinical ordering
    gleason_order = ["3+3", "3+4", "3+5", "4+3", "4+4", "4+5", "5+4", "5+5"]
    counts = gleason.value_counts().reset_index()
    counts.columns = ["Gleason", "Pacientes"]
    n = len(gleason)
    n_total = len(df)

    fig = px.bar(
        counts, x="Gleason", y="Pacientes",
        title=f"Distribuicao de Gleason ({n_amostral(n, n_total)})",
        text="Pacientes",
        category_orders={"Gleason": gleason_order},
    )
    return fig
```

### Top-N Grouping Helper
```python
def top_n_with_outros(series: pd.Series, n: int = 10) -> pd.DataFrame:
    """Return top N value counts with remaining grouped as 'Outros'."""
    counts = series.dropna().value_counts()
    if len(counts) <= n:
        result = counts.reset_index()
        result.columns = [series.name or "Categoria", "Pacientes"]
        return result

    top = counts.head(n)
    outros = counts.iloc[n:].sum()
    top["Outros"] = outros
    result = top.reset_index()
    result.columns = [series.name or "Categoria", "Pacientes"]
    return result
```

## Data Profile (from actual database)

Key statistics that drive chart design decisions:

| Field | Records with Data | Total | Completeness | Notes |
|-------|-------------------|-------|-------------|-------|
| cid_codigo | 771 | 851 | 90.6% | 33 unique CIDs; C61 dominates (57%) |
| ecog | 732 | 851 | 86.0% | 5 values (0-4); ECOG 0 dominates (80%) |
| estadiamento | 98 | 851 | 11.5% | TNM format, many variants; sparse |
| gleason | 298 | 851 | 35.0% | Mostly C61 patients; 285/298 are C61 |
| convenio | 850 | 851 | 99.9% | 15+ values; top 3 cover ~47% |
| parse_status | 851 | 851 | 100% | success=759, partial=90, error=2 |

**Implication for charts:** CID and convenio charts will be data-rich. ECOG will be clean but heavily skewed to 0. Staging chart will be sparse and needs prominent N indicator. Gleason is naturally filtered to C61.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| st.bar_chart (Streamlit native) | st.plotly_chart (Plotly) | Always for interactive needs | Hover tooltips, click events, better customization |
| plotly.graph_objects (verbose) | plotly.express (concise) | Plotly 4.0+ (2019) | 80% fewer lines for standard charts |
| **kwargs in st.plotly_chart | config parameter | Streamlit 2025 | Deprecated **kwargs; use config dict instead |

## Open Questions

1. **Staging grouping strategy**
   - What we know: Staging is stored as raw TNM (cT3N0M0, pT3aN0M0, etc.) with 40+ variants and only 98 records.
   - What's unclear: Should chart group by stage (I/II/III/IV) or by T component? Grouping requires clinical mapping logic.
   - Recommendation: For Phase 3, display raw TNM values grouped by the most common CIDs. Defer stage-group mapping to v2 (ADV-01) since it requires clinical validation.

2. **Chart layout: 2-column vs single-column**
   - What we know: Streamlit layout="wide" is set. Desktop usage confirmed (single-physician local app).
   - What's unclear: Whether 2-column layout makes charts too small.
   - Recommendation: Use 2-column for CID/ECOG and Convenio/Staging. Full-width for Gleason (since it's conditional and important for the dominant CID).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| plotly | All charts | Yes | 5.24.1 | -- |
| streamlit | Dashboard | Yes | 1.45.1 | -- |
| pandas | Data manipulation | Yes | (installed) | -- |

**No missing dependencies.** Plotly is already installed. Only action: add to requirements.txt.

## Sources

### Primary (HIGH confidence)
- Actual database query (2026-03-30): 901 patients, 851 clinical records, field completeness measured directly
- Streamlit docs: st.plotly_chart API (docs.streamlit.io/develop/api-reference/charts/st.plotly_chart)
- Existing codebase: data_layer.py, filters.py, patient_card.py patterns verified by reading source
- Plotly Express docs: px.bar, category_orders, color_discrete_sequence (plotly.com/python/)

### Secondary (MEDIUM confidence)
- Streamlit 2025-2026 release notes (docs.streamlit.io): **kwargs deprecation, treemap/sunburst selection support
- Project research SUMMARY.md: architecture patterns, pitfall catalog

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - plotly 5.24.1 already installed and verified working with Streamlit 1.45.1
- Architecture: HIGH - follows established patterns from Phase 2 (components/, data_layer, filters)
- Pitfalls: HIGH - data profile inspected directly; dirty Gleason value confirmed in database
- Data profile: HIGH - queried actual database, not estimates

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable stack, no fast-moving dependencies)
