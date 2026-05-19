# Phase 2: Clinical Views + Filters - Research

**Researched:** 2026-03-30
**Domain:** Streamlit multipage dashboard -- patient table, clinical detail view, sidebar filters
**Confidence:** HIGH

## Summary

Phase 2 transforms the existing patient list stub and detail page stub into fully functional clinical views. The foundation from Phase 1 (data_layer.py with `load_merged_df()`, multipage navigation via `st.navigation`, N amostral pattern) is solid and complete. This phase is pure Streamlit UI work -- no new dependencies, no database changes, no new data access patterns.

The three workstreams are: (1) enrich the patient list table with clinical columns + row selection for navigation, (2) build the clinical detail page with structured two-column layout and expandable sections, (3) add sidebar filters (CID, convenio, ECOG, estadiamento multiselect + existing name search). A key technical decision is how to navigate from patient list to detail: use `st.dataframe(on_select="rerun")` to capture the selected row, store `selected_patient_id` in `st.session_state`, then call `st.switch_page()` to navigate to the detail page. PDF download uses `st.download_button` reading from the local filesystem path stored in `pdf_path`.

**Primary recommendation:** Build in 3 plans -- (1) enriched patient list with row-click navigation, (2) clinical detail page with structured layout, (3) sidebar filters. All use existing `load_merged_df()` from data_layer.py with no new dependencies.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LIST-01 | Tabela exibe CID, estadiamento, ECOG, convenio, data_consulta | st.dataframe with column_config for formatting; columns already in load_merged_df() |
| LIST-02 | Tabela ordenavel por qualquer coluna | st.dataframe has built-in sorting -- no custom code needed |
| LIST-03 | Clicar/selecionar paciente navega para detalhe | st.dataframe(on_select="rerun", selection_mode="single-row") + st.switch_page() |
| DET-01 | Layout estruturado: diagnostico esquerda, dados clinicos direita | st.columns(2) -- left column for diagnosis/demographics, right for clinical data |
| DET-02 | Campos longos (evolucao, conduta, impressao) expansiveis | st.expander() for each long-text field |
| DET-03 | Dados vitais e ECOG/Karnofsky visiveis sem scroll | Place vitals in top metrics row using st.metric() before any expandable content |
| DET-04 | Medicamentos e exames em formato legivel | Parse JSON strings for exames_lab/exames_imagem; display medicamentos as formatted text |
| DET-05 | Download do PDF da consulta | st.download_button reading file from pdf_path (relative path: data/pdfs/...) |
| FILT-01 | Filtro CID multiselect sidebar | st.sidebar.multiselect with distinct cid_codigo values (82 distinct values) |
| FILT-02 | Filtro convenio multiselect sidebar | st.sidebar.multiselect with distinct convenio values (52 distinct values) |
| FILT-03 | Filtro ECOG range/multiselect | st.sidebar.multiselect with ECOG values 0-4 (clean integer strings) |
| FILT-04 | Filtro estadiamento multiselect | st.sidebar.multiselect with distinct estadiamento values (98 with data) |
| FILT-05 | Busca por nome (manter existente) | Already implemented in patient_list.py -- preserve as-is |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- **Stack**: Streamlit -- maintain current framework, do not migrate
- **Data**: Read-only -- dashboard does not modify data
- **Environment**: macOS local with conda
- **Compatibility**: Maintain existing structure (config/, core/, dashboard/, scraper/) intact
- **Data layer pattern**: All pages import from dashboard/data_layer.py, never instantiate repositories or run SQL directly
- **N amostral**: Every clinical metric displays sample size for transparency
- **Naming**: Portuguese domain terms for clinical fields; snake_case functions; PascalCase classes
- **Navigation**: st.Page with string paths for multipage routing (established in Phase 1)

## Standard Stack

### Core (already installed -- no new dependencies)

| Library | Version (installed) | Purpose | Why Standard |
|---------|-------------------|---------|--------------|
| streamlit | 1.45.1 | Dashboard framework | Already in use; supports all needed APIs (dataframe selection, expander, switch_page, column_config) |
| pandas | 2.2.3 | DataFrame filtering and display | Already in use via data_layer.py |

### No New Dependencies Needed

This phase is pure UI work on top of the existing stack. No `pip install` required.

**Verified:** `st.dataframe(on_select=...)` available since Streamlit 1.35.0. `st.switch_page()` available since 1.30.0. `st.query_params` available since 1.30.0. All well within our 1.45.1.

## Architecture Patterns

### Relevant Files

```
dashboard/
  app.py                  # Router -- already done (Phase 1)
  data_layer.py           # Data access -- already done (Phase 1)
  pages/
    patient_list.py       # EXISTS: has basic table + metrics, needs enrichment
    patient_detail.py     # EXISTS: stub, needs full implementation
    analytics.py          # Stub (Phase 3)
    export.py             # Stub (Phase 4)
  components/             # NEW: shared UI components
    filters.py            # NEW: sidebar filter widgets
    patient_card.py       # NEW: clinical data rendering helpers
```

### Pattern 1: Row Selection -> Page Navigation

**What:** User clicks a row in the patient table, app navigates to the detail page for that patient.
**When to use:** LIST-03 requirement.
**Example:**
```python
# In patient_list.py
event = st.dataframe(
    display_df,
    on_select="rerun",
    selection_mode="single-row",
    use_container_width=True,
    hide_index=True,
)

if event.selection.rows:
    selected_idx = event.selection.rows[0]
    selected_patient_id = df.iloc[selected_idx]["paciente_id"]
    st.session_state["selected_patient_id"] = selected_patient_id
    st.switch_page("dashboard/pages/patient_detail.py")
```
Source: [Streamlit dataframe row selections tutorial](https://docs.streamlit.io/develop/tutorials/elements/dataframe-row-selections)

**Important caveat:** `event.selection.rows` returns positional indices. Use `.iloc[]` not `.loc[]`. If the dataframe is filtered, indices reference the filtered dataframe, not the original.

### Pattern 2: Session State for Cross-Page Data

**What:** Store selected patient ID in session_state so the detail page can read it.
**When to use:** Any cross-page state (selected patient, applied filters).
**Example:**
```python
# In patient_detail.py
if "selected_patient_id" not in st.session_state:
    st.warning("Selecione um paciente na lista.")
    st.stop()

patient_id = st.session_state["selected_patient_id"]
df = load_merged_df()
patient = df[df["paciente_id"] == patient_id].iloc[0]
```

### Pattern 3: Shared Sidebar Filters

**What:** Centralized filter function that applies to the dataframe and returns filtered result.
**When to use:** FILT-01 through FILT-05 -- filters shared across patient_list (and later analytics/export).
**Example:**
```python
# In components/filters.py
def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all sidebar filters and return filtered DataFrame."""
    # Name search (FILT-05 -- already exists, migrate here)
    nome_filter = st.sidebar.text_input("Buscar por nome")
    if nome_filter:
        df = df[df["nome"].str.contains(nome_filter, case=False, na=False)]

    # CID multiselect (FILT-01)
    cid_options = sorted(df["cid_codigo"].dropna().unique())
    selected_cids = st.sidebar.multiselect("CID", cid_options)
    if selected_cids:
        df = df[df["cid_codigo"].isin(selected_cids)]

    # Convenio multiselect (FILT-02)
    convenio_options = sorted(df["convenio"].dropna().unique())
    selected_convenios = st.sidebar.multiselect("Convenio", convenio_options)
    if selected_convenios:
        df = df[df["convenio"].isin(selected_convenios)]

    # ECOG multiselect (FILT-03)
    ecog_options = sorted(df["ecog"].dropna().unique(), key=lambda x: int(x) if x.isdigit() else 999)
    selected_ecog = st.sidebar.multiselect("ECOG", ecog_options)
    if selected_ecog:
        df = df[df["ecog"].isin(selected_ecog)]

    # Estadiamento multiselect (FILT-04)
    staging_options = sorted(df["estadiamento"].dropna().unique())
    selected_staging = st.sidebar.multiselect("Estadiamento", staging_options)
    if selected_staging:
        df = df[df["estadiamento"].isin(selected_staging)]

    return df
```

### Pattern 4: Two-Column Clinical Detail Layout

**What:** Structured detail view with diagnosis on left, clinical data on right.
**When to use:** DET-01.
**Example:**
```python
left, right = st.columns(2)

with left:
    st.subheader("Diagnostico")
    st.write(f"**CID:** {patient['cid_codigo']} - {patient['cid_descricao']}")
    st.write(f"**Estadiamento:** {patient['estadiamento']}")
    st.write(f"**Gleason:** {patient['gleason']}")
    # Demographics
    st.write(f"**Idade:** {patient['idade']}")
    st.write(f"**Convenio:** {patient['convenio']}")

with right:
    st.subheader("Dados Clinicos")
    # Vitals as metrics (DET-03 -- visible without scroll)
    v1, v2, v3, v4 = st.columns(4)
    v1.metric("ECOG", patient["ecog"])
    v2.metric("Peso", patient["peso"])
    v3.metric("IMC", patient["imc"])
    v4.metric("PA", f"{patient['pas']}/{patient['pad']}")
```

### Pattern 5: Expandable Long Text Fields

**What:** Use st.expander for evolucao, conduta, impressao -- long text that should not clutter the page.
**When to use:** DET-02.
**Example:**
```python
with st.expander("Evolucao", expanded=False):
    st.write(patient["evolucao"] or "Nao disponivel")

with st.expander("Conduta", expanded=False):
    st.write(patient["conduta"] or "Nao disponivel")

with st.expander("Impressao", expanded=False):
    st.write(patient["impressao"] or "Nao disponivel")
```

### Pattern 6: PDF Download

**What:** Download button for the patient's consultation PDF.
**When to use:** DET-05.
**Example:**
```python
from pathlib import Path

pdf_path = patient["pdf_path"]
if pdf_path and Path(pdf_path).exists():
    with open(pdf_path, "rb") as f:
        st.download_button(
            label="Download PDF da Consulta",
            data=f.read(),
            file_name=Path(pdf_path).name,
            mime="application/pdf",
        )
else:
    st.info("PDF nao disponivel para este paciente.")
```

### Anti-Patterns to Avoid

- **Using st_aggrid or third-party table components:** Unnecessary for 901 patients. st.dataframe with column_config is sufficient and avoids dependency bloat.
- **Building custom pagination:** st.dataframe handles large datasets natively with virtual scrolling.
- **Using query_params for patient selection:** query_params has known persistence issues across page navigation. Use session_state instead -- it is reliable and simpler.
- **Putting filter logic inside each page:** Extract to components/filters.py so filters are shared across patient_list, analytics, and export pages.
- **Reading PDF into memory on page load:** Only read PDF bytes when user clicks the download button. Use st.download_button which lazily loads.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Table sorting | Custom sort buttons/logic | st.dataframe built-in sorting | Built-in, zero code, handles all types |
| Row selection | Custom radio/checkbox per row | st.dataframe(on_select="rerun") | Native API, returns positional indices |
| Page navigation | Custom URL routing / iframe tricks | st.switch_page() | Official API, works with st.navigation |
| Expandable sections | Custom show/hide with session_state | st.expander() | Native widget, handles state automatically |
| Column formatting | Manual string formatting in DataFrame | st.column_config (NumberColumn, TextColumn) | Declarative, handles alignment and display |
| File download | Custom HTTP endpoint for file serving | st.download_button() | Native, handles MIME types and streaming |
| Multiselect filter | Custom checkbox groups | st.sidebar.multiselect() | Native widget, returns list of selected values |

## Common Pitfalls

### Pitfall 1: Dataframe Selection Index Mismatch After Filtering
**What goes wrong:** After filtering the dataframe (e.g., by name or CID), `event.selection.rows` returns indices into the filtered dataframe. If you use these indices on the original (unfiltered) dataframe, you get the wrong patient.
**Why it happens:** st.dataframe returns positional indices, not label-based indices.
**How to avoid:** Always use `.iloc[]` on the SAME dataframe that was passed to `st.dataframe()`. Reset index on the filtered dataframe before displaying.
**Warning signs:** Clicking a patient opens a different patient's detail page.

### Pitfall 2: Sorting Resets Row Selections
**What goes wrong:** User sorts the table by ECOG, then clicks a row -- but the selection indices refer to the pre-sort order.
**Why it happens:** Streamlit's built-in dataframe sorting resets selections.
**How to avoid:** Document this as expected behavior. For critical selection flows, consider pre-sorting the dataframe in Python before passing to st.dataframe, so the display order matches the index order.
**Warning signs:** Wrong patient selected after user sorts a column.

### Pitfall 3: JSON Fields Displayed as Raw Strings
**What goes wrong:** `exames_lab`, `exames_imagem`, and `antecedentes_familiares` are stored as JSON strings in SQLite. Displaying them raw shows `{"key": "value"}` text.
**Why it happens:** SQLAlchemy Text columns return raw strings; pandas does not auto-parse JSON.
**How to avoid:** Parse JSON fields with `json.loads()` before display. Handle malformed JSON gracefully (try/except returning raw text as fallback).
**Warning signs:** Detail page shows raw JSON brackets and quotes.

### Pitfall 4: None/NaN Display in Clinical Fields
**What goes wrong:** Empty clinical fields show "None" or "nan" in the UI, which looks broken.
**Why it happens:** Pandas NaN and Python None render as strings in st.write() and st.metric().
**How to avoid:** Use a helper function: `display_value(val, default="--")` that returns the default for None/NaN values. Apply consistently across all fields.
**Warning signs:** "nan" or "None" text visible anywhere in the UI.

### Pitfall 5: Sidebar Filter Options Computed from Unfiltered Data
**What goes wrong:** If filter options are computed from the already-filtered dataframe, selecting one filter reduces options in other filters, confusing users.
**Why it happens:** Cascading filter computation.
**How to avoid:** Compute filter options from the ORIGINAL unfiltered dataframe (load_merged_df()). Apply all selected filters to get the result, but show all possible options.
**Warning signs:** Selecting CID "C61" removes convenio options that exist for other CIDs.

### Pitfall 6: Large Multiselect Dropdowns (82 CIDs, 52 Convenios)
**What goes wrong:** 82 CID codes in a multiselect is hard to scan and select from.
**Why it happens:** Many distinct values in oncology data.
**How to avoid:** Sort alphabetically. For CID, consider showing "C61 - Neoplasia maligna da prostata" format (code + description) to help identification. Limit display to values that actually have patients.
**Warning signs:** User cannot find their desired CID in a long unsorted list.

### Pitfall 7: PDF Path Relative vs Absolute
**What goes wrong:** `pdf_path` in the database stores relative paths like `data/pdfs/filename.pdf`. If the working directory is not the project root, `Path(pdf_path).exists()` returns False.
**Why it happens:** Streamlit's working directory depends on how it is launched.
**How to avoid:** Resolve pdf_path relative to the project root (use settings.pdf_dir or a known base path). Never assume CWD.
**Warning signs:** "PDF nao disponivel" for patients that clearly have PDFs.

## Data Profile (for Filter Design)

| Field | Distinct Values | Notes |
|-------|----------------|-------|
| cid_codigo | 82 | Include cid_descricao for readability |
| convenio | 52 | Direct string values |
| ecog | 5 (0,1,2,3,4) | Clean integers as strings; 589 patients are ECOG 0 |
| estadiamento | ~varied | Only 98 patients have staging data -- sparse |
| Total patients | 901 | 851 with clinical_data records |

## Code Examples

### Complete Patient List with Selection and Filters

```python
# patient_list.py - enriched version
import pandas as pd
import streamlit as st

from dashboard.data_layer import load_merged_df, n_amostral
from dashboard.components.filters import apply_sidebar_filters

st.header("Lista de Pacientes")

df = load_merged_df()
if df.empty:
    st.warning("Nenhum paciente extraido ainda.")
    st.stop()

# Metrics (already exist from Phase 1 -- keep)
total = len(df)
# ... metrics code ...

# Apply filters (from shared component)
filtered_df = apply_sidebar_filters(df)

st.markdown(f"**{len(filtered_df)}** pacientes encontrados")

# Display table with selection
display_cols = ["nome", "cid_codigo", "estadiamento", "ecog", "convenio", "data_consulta"]
available = [c for c in display_cols if c in filtered_df.columns]

event = st.dataframe(
    filtered_df[available].reset_index(drop=True),
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    column_config={
        "nome": st.column_config.TextColumn("Nome", width="large"),
        "cid_codigo": st.column_config.TextColumn("CID"),
        "estadiamento": st.column_config.TextColumn("Estadiamento"),
        "ecog": st.column_config.NumberColumn("ECOG", format="%d"),
        "convenio": st.column_config.TextColumn("Convenio"),
        "data_consulta": st.column_config.TextColumn("Data Consulta"),
    },
)

# Navigate to detail on row click (LIST-03)
if event.selection.rows:
    idx = event.selection.rows[0]
    patient_id = filtered_df.iloc[idx]["paciente_id"]
    st.session_state["selected_patient_id"] = patient_id
    st.switch_page("dashboard/pages/patient_detail.py")
```

### Display Value Helper

```python
# In components/patient_card.py
import json
import pandas as pd


def display_value(val, default: str = "--") -> str:
    """Safely format a value for display, handling None/NaN."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    return str(val).strip() or default


def parse_json_field(val, default=None):
    """Parse a JSON string field, returning default on failure."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default or {}
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return default or {}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| st.experimental_get_query_params | st.query_params | Streamlit 1.30 | Use session_state instead for cross-page state -- query_params has persistence bugs |
| pages/ directory convention | st.navigation + st.Page | Streamlit 1.36 | Already adopted in Phase 1 |
| st.data_editor for selection | st.dataframe(on_select=) | Streamlit 1.35 | Native row selection without edit mode |

## Open Questions

1. **ECOG as string vs integer in filters**
   - What we know: ECOG stored as String column, values are clean "0"-"4"
   - What's unclear: Should filter show as multiselect or slider?
   - Recommendation: Use multiselect (only 5 values). Simpler, consistent with other filters.

2. **CID display format in multiselect**
   - What we know: 82 distinct CID codes; cid_descricao also available
   - What's unclear: Show just code or code+description in filter?
   - Recommendation: Show "C61 - Neoplasia maligna da prostata" in filter dropdown for usability. Filter on cid_codigo internally.

3. **Filter state persistence across pages**
   - What we know: session_state persists across page switches. Sidebar filters reset on page change because they are widget-driven.
   - What's unclear: Should filters persist when user navigates to detail and back?
   - Recommendation: Store filter selections in session_state with default_value parameter on widgets. This way filters survive page navigation.

## Sources

### Primary (HIGH confidence)
- [Streamlit st.dataframe docs](https://docs.streamlit.io/develop/api-reference/data/st.dataframe) -- on_select, selection_mode, column_config
- [Streamlit dataframe row selections tutorial](https://docs.streamlit.io/develop/tutorials/elements/dataframe-row-selections) -- complete code example
- [Streamlit st.switch_page docs](https://docs.streamlit.io/develop/api-reference/navigation/st.switch_page) -- programmatic page navigation
- [Streamlit column_config docs](https://docs.streamlit.io/develop/api-reference/data/st.column_config) -- TextColumn, NumberColumn, LinkColumn
- [Streamlit multipage navigation concepts](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) -- st.Page + st.navigation
- Project codebase: data_layer.py, patient_list.py, patient_detail.py, database.py, app.py -- verified all APIs and data shapes

### Secondary (MEDIUM confidence)
- [Streamlit query_params issue #10406](https://github.com/streamlit/streamlit/issues/10406) -- persistence bugs confirmed, validates session_state recommendation
- [Streamlit 2025 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2025) -- column_config enhancements

### Data verification (HIGH confidence)
- SQLite database queried directly: 901 patients, 851 clinical records, 82 CIDs, 52 convenios, 5 ECOG values (0-4), 98 with estadiamento
- PDF paths verified: stored as relative paths (data/pdfs/...), files exist on disk

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- no new dependencies, all APIs verified in installed Streamlit 1.45.1
- Architecture: HIGH -- patterns from official Streamlit docs, validated against existing codebase
- Pitfalls: HIGH -- index mismatch and JSON display are well-documented Streamlit issues; data verified against actual database

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable -- Streamlit APIs are mature, no breaking changes expected)
