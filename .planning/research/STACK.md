# Technology Stack: Clinical Data Visualization Milestone

**Project:** PEP Pacientes - Dashboard Clinico
**Researched:** 2026-03-30
**Mode:** Ecosystem research for visualization layer on existing Streamlit app

## Recommended Stack

### Core Framework (Keep)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Streamlit | >=1.55.0 | Dashboard framework | Already in use. v1.55 adds dynamic containers (tabs with on_change), widget binding, badge support, and CSS color support in markdown -- all directly useful for clinical dashboards. Upgrade from >=1.30. |
| Python | 3.12 | Runtime | Already in use. Required for pandas 3.x compatibility. |

**Confidence:** HIGH -- verified via Streamlit 2026 release notes.

### Charting Library

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Plotly | >=6.6.0 | All interactive charts | **Primary charting library.** Plotly Express provides the most compact code for the chart types needed: bar charts (CID distribution), pie/sunburst (convenio breakdown), histograms (age/Gleason), treemaps (CID hierarchy), scatter (ECOG vs age). Version 6.x uses Narwhals for faster DataFrame handling (no in-memory copies with pandas 3.x). Built-in hover tooltips are critical for clinical data where you need to see patient details on mouseover. |

**Why Plotly over Altair:** Altair is faster for large datasets (>10K rows) but this project has ~900 patients. Plotly's advantage: (1) richer chart types out of the box (sunburst, treemap, sankey -- useful for clinical pathways), (2) better hover/tooltip customization for showing patient-level details, (3) Plotly Express syntax is more concise than Altair's Grammar of Graphics for standard chart types. Altair's row limits would not be hit at this scale, but Plotly's richer interactivity wins for a clinical dashboard.

**Why NOT Matplotlib/Seaborn:** Static charts. No hover, no click interactions. The whole point of this dashboard is interactive exploration -- click a CID bar to filter, hover to see counts. Matplotlib is for publication figures, not dashboards.

**Why NOT Streamlit native charts:** They are Altair wrappers limited to single-trace line/bar/scatter. Cannot do sunburst, treemap, multi-trace, or custom tooltips. Too limited for clinical analytics.

**Confidence:** HIGH -- Plotly 6.6.0 verified on PyPI (released 2026-03-02).

### Data Handling

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| pandas | >=2.0,<3.0 | DataFrame manipulation | Already in use. Pin below 3.0 for now -- pandas 3.0 (released 2026-01-21) introduces Copy-on-Write semantics and string dtype by default, which may break existing code. Upgrade to 3.x in a separate effort. |
| SQLAlchemy | >=2.0 | Database ORM | Already in use. Use `pd.read_sql()` with SQLAlchemy connection for efficient queries with clinical_data JOINs. |

**Confidence:** HIGH -- pandas 3.0 breaking changes verified via release notes. Conservative pin is the right call.

### Streamlit Components (New Additions)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| streamlit (native) | >=1.55 | `st.column_config` for rich dataframes | Use LinkColumn, ProgressColumn, NumberColumn formatting for clinical data tables. Native -- no extra install. |
| streamlit (native) | >=1.55 | `st.navigation` + `st.Page` for multipage | Split dashboard into pages: Overview, Patient Detail, Analytics, Export. Native -- no extra install. |
| streamlit (native) | >=1.55 | `st.badge` for status indicators | Color-coded badges for ECOG levels, extraction status, data completeness flags. Native -- no extra install. |

**Confidence:** HIGH -- all native Streamlit features, verified in 2025-2026 release notes.

### Components NOT Recommended

| Library | Why Not |
|---------|---------|
| streamlit-aggrid | Overkill for ~900 rows. Native `st.dataframe` with `column_config` handles this scale well. AgGrid adds JS complexity and maintenance burden for marginal benefit. Use only if you later need cell-level editing (but this dashboard is read-only). |
| streamlit-extras | Scattered utility library. The specific features needed (metric cards, styled containers) are now available natively in Streamlit 1.55. |
| streamlit-plotly-events | For capturing click events on Plotly charts. Tempting for "click CID bar to filter" but fragile third-party component. Better to use Streamlit's native session_state + selectbox for filtering. Revisit only if click-to-filter becomes a hard requirement. |
| streamlit-elements | Heavy component for custom layouts. Unnecessary complexity for this use case. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| openpyxl | (any) | Excel export | Already in use. Keep for enriched clinical data export. |

## Data Architecture for Visualization Layer

### Query Pattern

The key pattern for this milestone is JOINing `patients` and `clinical_data` tables efficiently:

```python
# Repository method pattern
def get_patients_with_clinical_data(self) -> pd.DataFrame:
    query = """
    SELECT p.*, c.cid_codigo, c.cid_descricao, c.estadiamento,
           c.gleason, c.ecog, c.convenio, c.peso, c.altura, c.imc,
           c.medicamentos_em_uso, c.evolucao, c.conduta,
           c.data_nascimento, c.idade
    FROM patients p
    LEFT JOIN clinical_data c ON p.paciente_id = c.paciente_id
    """
    return pd.read_sql(query, self.engine)
```

### Caching Strategy

```python
# Use st.cache_data (not st.cache_resource) for DataFrames
# TTL of 5 minutes -- data changes only on re-extraction
@st.cache_data(ttl=300)
def load_clinical_data():
    repo = get_repo()
    return repo.get_patients_with_clinical_data()
```

**Why `st.cache_data`:** For serializable data (DataFrames). `st.cache_resource` is for non-serializable objects (DB connections, models). The current code incorrectly uses `st.cache_resource` for the repository -- fine for the connection object, but cached DataFrames should use `st.cache_data`.

### Multipage Structure

```
dashboard/
  app.py              # Entrypoint with st.navigation
  pages/
    overview.py       # KPI metrics + distribution charts
    patient_detail.py # Individual patient clinical view
    analytics.py      # Cross-patient analytics (CID, staging, etc.)
    export.py         # Enriched export with clinical data
```

Use `st.navigation` (not pages/ directory auto-discovery) for explicit control over page order and grouping.

## Chart Type Mapping for Clinical Data

| Clinical Data | Chart Type | Plotly Function | Notes |
|---------------|------------|-----------------|-------|
| CID distribution | Horizontal bar | `px.bar` | Top 20 CIDs, sorted by count |
| Estadiamento | Stacked bar or pie | `px.pie` / `px.bar` | Group by cancer type |
| Gleason score | Histogram | `px.histogram` | Only for prostate (CID C61) |
| ECOG distribution | Bar with color | `px.bar(color=)` | Color-code 0-4 severity |
| Convenio breakdown | Pie/donut | `px.pie(hole=0.4)` | Insurance distribution |
| Age distribution | Histogram | `px.histogram` | Calculated from data_nascimento |
| BMI distribution | Histogram | `px.histogram` | From imc field |
| CID hierarchy | Sunburst | `px.sunburst` | CID chapter > group > code |
| Data completeness | Heatmap | `px.imshow` | Which fields are filled per patient |
| Timeline | Scatter/line | `px.scatter` | Consultations over time |

## Installation

```bash
# Upgrade existing
pip install --upgrade "streamlit>=1.55" "plotly>=6.6"

# Pin pandas below 3.0 to avoid breaking changes
pip install "pandas>=2.0,<3.0"

# Everything else already installed -- no new dependencies needed
```

**Total new dependencies: 1 (plotly).** Everything else is either already installed or native Streamlit.

## Updated requirements.txt Additions

```
plotly>=6.6
streamlit>=1.55
pandas>=2.0,<3.0
```

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Charting | Plotly 6.x | Altair 5.x | Altair lacks sunburst/treemap. Grammar of Graphics is more verbose for standard charts at this scale. |
| Charting | Plotly 6.x | Matplotlib + Seaborn | Static, no interactivity. Wrong tool for dashboards. |
| Charting | Plotly 6.x | ECharts (streamlit-echarts) | Third-party component, less Python-native, smaller community in Streamlit ecosystem. |
| DataFrames | Native st.dataframe | streamlit-aggrid | AgGrid is overkill for read-only display of ~900 rows. |
| Multipage | st.navigation | pages/ directory | st.navigation gives explicit control over page order, grouping, and dynamic visibility. |
| Export | openpyxl (keep) | xlsxwriter | Already using openpyxl. No reason to switch. |

## Sources

- [Streamlit 2026 Release Notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) - v1.55.0 features
- [Streamlit 2025 Release Notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2025) - badge, column_config updates
- [Streamlit Chart Elements API](https://docs.streamlit.io/develop/api-reference/charts) - native chart capabilities
- [Streamlit Multipage Apps Docs](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) - st.navigation API
- [Streamlit column_config Docs](https://docs.streamlit.io/develop/api-reference/data/st.column_config) - DataFrame formatting
- [Plotly 6.0 Release](https://community.plotly.com/t/new-releases-plotly-js-3-0-plotly-py6-0-dash-3-0-0rc1/90292) - Narwhals, Plotly.js 3.0
- [Plotly PyPI](https://pypi.org/project/plotly/) - v6.6.0 current
- [Plotly Sunburst Charts](https://plotly.com/python/sunburst-charts/) - hierarchical visualization
- [Plotly Treemap Charts](https://plotly.com/python/treemaps/) - nested rectangles
- [Pandas 3.0 What's New](https://pandas.pydata.org/docs/dev/whatsnew/v3.0.0.html) - breaking changes
- [Streamlit Chart Libraries Comparison](https://dev.to/squadbase/streamlit-chart-libraries-comparison-a-frontend-developers-guide-54il) - Plotly vs Altair vs native
