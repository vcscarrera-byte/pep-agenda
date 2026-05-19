# Architecture Patterns

**Domain:** Clinical oncology patient dashboard (multi-view Streamlit app)
**Researched:** 2026-03-30

## Recommended Architecture

### Pattern: st.navigation + st.Page Multi-Page App

Use Streamlit's modern `st.navigation()` / `st.Page()` API (not the legacy `pages/` directory convention). The entrypoint file (`dashboard/app.py`) acts as a router and frame -- shared sidebar, caching setup, and page config live there. Each page is a separate Python file in `dashboard/pages/`.

**Why this over tabs or a single monolithic file:**
- Each view (patient list, patient detail, analytics, timeline) has distinct data needs and layout -- tabs force all to load simultaneously and share one scroll context
- `st.navigation` gives sidebar navigation with grouped sections, URL routing, and clean back/forward browser behavior
- Pages only execute when selected (no wasted computation on hidden tabs)
- Code organization maps 1:1 to features -- easy to add/remove views

### Directory Structure (Target)

```
dashboard/
  app.py                    # Entrypoint: st.navigation router + shared frame
  components/
    __init__.py
    filters.py              # Shared filter sidebar component
    metrics.py              # Reusable metric cards
    charts.py               # Chart builders (Plotly wrappers)
    patient_card.py         # Patient detail card component
  pages/
    __init__.py
    patient_list.py         # Patient list with search + filters
    patient_detail.py       # Single patient clinical view
    analytics.py            # Population-level clinical analytics
    timeline.py             # Temporal evolution per patient
    export.py               # Export with clinical data enrichment
  data_layer.py             # Cached data loading functions
```

### Component Boundaries

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `app.py` (Router) | Page registration, sidebar frame, page_config, shared CSS | All pages via st.navigation |
| `data_layer.py` | Cached data loading from Repository, DataFrame joins, derived columns | Repository (core/), all pages consume its output |
| `pages/patient_list.py` | Searchable/filterable patient table, row selection triggers detail | data_layer, components/filters, session_state for selected patient |
| `pages/patient_detail.py` | Full clinical view for one patient: demographics, clinical data, PDF | data_layer, session_state (reads selected_patient_id) |
| `pages/analytics.py` | Population charts: CID distribution, estadiamento, Gleason, convenio, ECOG | data_layer, components/charts |
| `pages/timeline.py` | Temporal view per patient: multiple consultations over time | data_layer, session_state (reads selected_patient_id) |
| `pages/export.py` | CSV/Excel export with full clinical data join | data_layer |
| `components/filters.py` | Reusable sidebar filter widgets (CID, estadiamento, convenio, etc.) | session_state (writes filter state) |
| `components/charts.py` | Plotly chart builders (bar, pie, histogram) | Called by analytics page |
| `components/patient_card.py` | Renders a patient's clinical data in structured layout | Called by patient_detail page |

### Data Flow

```
SQLite DB (data/pep_pacientes.db)
    |
    v
PatientRepository (core/repository.py)
    |  get_all_as_dataframe()
    |  get_clinical_data_as_dataframe()
    v
data_layer.py  [@st.cache_data with TTL]
    |  load_patients_df()     --> patients DataFrame
    |  load_clinical_df()     --> clinical_data DataFrame
    |  load_merged_df()       --> LEFT JOIN on paciente_id
    v
st.session_state
    |  Stores: selected_patient_id, active filters, page-specific state
    v
Pages (patient_list, patient_detail, analytics, timeline, export)
    |  Read from data_layer (cached) + session_state (filters/selection)
    |  Write to session_state (user interactions)
    v
Components (filters, charts, patient_card)
    |  Stateless rendering functions, receive data as arguments
    v
User sees rendered Streamlit UI
```

**Data flows DOWN only.** Pages never write to the database. Components never access Repository directly. All data access goes through `data_layer.py` which handles caching.

## Key Architecture Decisions

### 1. Centralized Data Layer with Caching

Create `dashboard/data_layer.py` as the single point of data access for all pages.

```python
import streamlit as st
import pandas as pd
from core.repository import PatientRepository

@st.cache_resource
def _get_repo():
    """Singleton repository -- shared across sessions."""
    return PatientRepository()

@st.cache_data(ttl=300)  # 5-minute TTL
def load_patients_df() -> pd.DataFrame:
    return _get_repo().get_all_as_dataframe()

@st.cache_data(ttl=300)
def load_clinical_df() -> pd.DataFrame:
    return _get_repo().get_clinical_data_as_dataframe()

@st.cache_data(ttl=300)
def load_merged_df() -> pd.DataFrame:
    """Patients LEFT JOIN clinical_data on paciente_id."""
    patients = load_patients_df()
    clinical = load_clinical_df()
    if clinical.empty:
        return patients
    return patients.merge(clinical, on="paciente_id", how="left", suffixes=("", "_clin"))
```

**Why:**
- `@st.cache_resource` for PatientRepository (singleton, holds session_factory -- not serializable)
- `@st.cache_data(ttl=300)` for DataFrames (serializable, returns copies to prevent mutation, auto-expires for freshness)
- TTL of 5 minutes is appropriate because data only changes when user runs extraction CLI (not during dashboard use)
- All pages call `load_merged_df()` -- single consistent dataset, no duplicate DB queries

### 2. st.navigation Router in app.py

```python
import streamlit as st

st.set_page_config(page_title="PEP Pacientes", page_icon="...", layout="wide")

# Page definitions
patient_list = st.Page("pages/patient_list.py", title="Pacientes", icon=":material/group:", default=True)
patient_detail = st.Page("pages/patient_detail.py", title="Detalhe Clinico", icon=":material/person:")
analytics = st.Page("pages/analytics.py", title="Analytics", icon=":material/analytics:")
timeline = st.Page("pages/timeline.py", title="Timeline", icon=":material/timeline:")
export = st.Page("pages/export.py", title="Exportar", icon=":material/download:")

pg = st.navigation({
    "Pacientes": [patient_list, patient_detail],
    "Analise": [analytics, timeline],
    "Dados": [export],
})

# Shared sidebar content (appears on ALL pages)
st.sidebar.markdown("---")
from dashboard.data_layer import load_patients_df, load_clinical_df
total = len(load_patients_df())
clinical = len(load_clinical_df())
st.sidebar.caption(f"{total} pacientes | {clinical} com dados clinicos")

pg.run()
```

**Why grouped navigation:**
- "Pacientes" group: list + detail are the primary clinical workflow
- "Analise" group: population analytics + temporal views are research-oriented
- "Dados" group: export is a utility function, less frequent

### 3. Cross-Page State via session_state

Use `st.session_state` to pass selected patient between pages:

```python
# In patient_list.py -- when user clicks a patient row
st.session_state["selected_patient_id"] = selected_id
st.switch_page("pages/patient_detail.py")

# In patient_detail.py -- reads the selection
patient_id = st.session_state.get("selected_patient_id")
if not patient_id:
    st.warning("Selecione um paciente na lista.")
    st.stop()
```

**Why session_state over query params:**
- Patient IDs are internal identifiers, not user-facing
- No need for URL shareability (single-user local app)
- Simpler than query param encoding/decoding

### 4. Plotly for Clinical Charts

Use Plotly (via `plotly.express`) for analytics charts instead of Streamlit's built-in charts or Matplotlib.

**Why Plotly:**
- Interactive by default (hover shows exact values -- critical for clinical data inspection)
- `st.plotly_chart` is first-class in Streamlit
- Bar charts for CID distribution, pie for convenio breakdown, histograms for ECOG/Gleason
- Already in the Python data science ecosystem, no learning curve

## Patterns to Follow

### Pattern 1: Reusable Filter Sidebar

Centralize filter logic in `components/filters.py` to avoid duplicating filter widgets across pages.

```python
# components/filters.py
import streamlit as st
import pandas as pd

def apply_clinical_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return filtered DataFrame."""
    st.sidebar.header("Filtros Clinicos")

    # CID filter
    if "cid_codigo" in df.columns:
        cids = sorted(df["cid_codigo"].dropna().unique())
        selected_cids = st.sidebar.multiselect("CID", cids)
        if selected_cids:
            df = df[df["cid_codigo"].isin(selected_cids)]

    # Estadiamento filter
    if "estadiamento" in df.columns:
        stages = sorted(df["estadiamento"].dropna().unique())
        selected_stages = st.sidebar.multiselect("Estadiamento", stages)
        if selected_stages:
            df = df[df["estadiamento"].isin(selected_stages)]

    # ... more filters
    return df
```

**When:** Any page that shows filtered patient data (patient_list, analytics, export).

### Pattern 2: Component Functions (Not Classes)

Streamlit re-executes top-to-bottom on every interaction. Stateful classes fight this model. Use pure functions that take data in and render UI.

```python
# components/patient_card.py
def render_clinical_summary(row: pd.Series):
    """Render clinical data card for one patient."""
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**CID:** {row.get('cid_codigo', '-')} - {row.get('cid_descricao', '-')}")
        st.markdown(f"**Estadiamento:** {row.get('estadiamento', '-')}")
        st.markdown(f"**ECOG:** {row.get('ecog', '-')}")
    with col2:
        st.markdown(f"**Gleason:** {row.get('gleason', '-')}")
        st.markdown(f"**Peso:** {row.get('peso', '-')} | **Altura:** {row.get('altura', '-')} | **IMC:** {row.get('imc', '-')}")
        st.markdown(f"**PA:** {row.get('pas', '-')}/{row.get('pad', '-')}")
```

**When:** Always. Never use OOP for Streamlit UI components.

### Pattern 3: Lazy Page Data Loading

Each page should call `load_merged_df()` at the top, but the cache ensures no redundant DB queries.

```python
# pages/analytics.py
from dashboard.data_layer import load_merged_df
from dashboard.components.filters import apply_clinical_filters

df = load_merged_df()
df = apply_clinical_filters(df)

# Now build charts from filtered df
```

**When:** Every page. The caching layer makes this cheap.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Global DataFrame in session_state
**What:** Storing the full DataFrame in `st.session_state` and mutating it across pages.
**Why bad:** Session state is not cached with TTL, creates stale data issues, mutation across pages causes bugs, and DataFrame copies in session state waste memory.
**Instead:** Use `@st.cache_data` with TTL in data_layer.py. Each page gets a fresh copy from cache.

### Anti-Pattern 2: One Giant app.py with Tabs
**What:** Putting all views (list, detail, analytics, timeline) in a single file using `st.tabs()`.
**Why bad:** 500+ line file becomes unmaintainable. All tab content loads on every rerun even when hidden. Cannot URL-route to a specific view.
**Instead:** Multi-page with `st.navigation`.

### Anti-Pattern 3: Direct DB Access from Pages
**What:** Instantiating `PatientRepository()` inside each page file.
**Why bad:** Multiple session factories, no shared caching, inconsistent data if one page refreshes and another does not.
**Instead:** All DB access through `data_layer.py` which provides a single cached pipeline.

### Anti-Pattern 4: Putting Filters in Page Body (Not Sidebar)
**What:** Rendering filter widgets in the main content area.
**Why bad:** Filters consume vertical space that should show data. Users expect filters in sidebar for dashboard-type apps. Filters disappear when scrolling.
**Instead:** Always use `st.sidebar` for filter widgets. Main area is for data display.

## Build Order (Dependencies)

The components have clear dependencies that dictate implementation order:

```
Phase 1: Foundation (no dependencies)
  data_layer.py           -- cached data loading, merged DataFrame
  app.py refactor         -- st.navigation router replacing current monolith
  components/filters.py   -- reusable filter widgets
  components/metrics.py   -- metric card helpers

Phase 2: Primary Views (depends on Phase 1)
  pages/patient_list.py   -- main landing page, patient search/filter/select
  pages/patient_detail.py -- clinical detail view (depends on session_state flow from list)

Phase 3: Analytics (depends on Phase 1, independent of Phase 2)
  components/charts.py    -- Plotly chart builders
  pages/analytics.py      -- population-level clinical charts

Phase 4: Advanced Views (depends on Phases 1-2)
  pages/timeline.py       -- temporal evolution (needs patient selection from Phase 2)
  pages/export.py         -- enriched export (uses same merged DataFrame from Phase 1)
```

**Ordering rationale:**
1. **Data layer first** -- everything depends on it
2. **Patient list + detail** -- core clinical workflow, validates the data layer works
3. **Analytics** -- can be built in parallel with Phase 2 since it only needs data_layer, but best to validate data layer with simpler views first
4. **Timeline + export** -- build on patterns established in earlier phases

## Scalability Considerations

| Concern | At 1K patients (current) | At 10K patients | At 50K patients |
|---------|--------------------------|-----------------|-----------------|
| DataFrame loading | Instant (<100ms) | Sub-second, cache handles it | Consider pagination or pre-aggregation |
| Filtering | In-memory pandas, instant | Still fine with pandas | Move filters to SQL queries in repository |
| Chart rendering | Plotly handles easily | May need chart-level aggregation | Pre-compute aggregations in data_layer |
| SQLite performance | No concern | Add composite indexes | Consider PostgreSQL migration |
| Patient detail | Single row lookup, instant | Same | Same |

For the current scale (~900 patients), in-memory pandas filtering is the correct approach. No premature optimization needed.

## Sources

- [Streamlit Multi-Page Apps: st.Page and st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) -- HIGH confidence
- [Streamlit Caching Overview](https://docs.streamlit.io/develop/concepts/architecture/caching) -- HIGH confidence
- [Streamlit Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) -- HIGH confidence
- [Streamlit Multi-Page Overview](https://docs.streamlit.io/develop/concepts/multipage-apps/overview) -- HIGH confidence
- [st.cache_data docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data) -- HIGH confidence
- [st.cache_resource docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource) -- HIGH confidence

---

*Architecture research: 2026-03-30*
