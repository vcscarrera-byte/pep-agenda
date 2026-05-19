# Phase 4: Alerts + Export - Research

**Researched:** 2026-03-30
**Domain:** Streamlit visual alerts, DataFrame export (CSV/Excel), clinical data presentation
**Confidence:** HIGH

## Summary

Phase 4 adds two features to the existing Streamlit dashboard: (1) visual alert flags for patients needing attention (ECOG >= 3 or incomplete data), with an alert count in the metrics panel, and (2) full clinical data export (CSV + Excel) that respects applied sidebar filters.

The codebase already has all infrastructure needed. The `data_layer.py` provides `load_merged_df()` with the full JOIN. The `components/filters.py` returns a filtered DataFrame. The `pages/export.py` is a stub waiting for implementation. Pandas + openpyxl are already in `requirements.txt` and installed. No new dependencies are needed.

**Primary recommendation:** Add alert computation as a reusable function in `dashboard/components/alerts.py`, integrate alert flags into patient_list.py and patient_detail.py, and implement the export page using `st.download_button` with `df.to_csv()` / `df.to_excel()` on the filtered DataFrame.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ALERT-01 | Flag visual para pacientes com ECOG >= 3 | Add color/emoji column to patient list dataframe; show warning banner in detail page. ECOG field is string in DB — needs int conversion with safe fallback. |
| ALERT-02 | Flag visual para pacientes com dados incompletos (parse parcial/falho) | Check `parse_status` column (values: "success", "error", null) and `extraction_status` (PENDING, SUCCESS, PARTIAL, ERROR). Combine into boolean alert column. |
| ALERT-03 | Contagem de alertas no painel de metricas | Add metric cards for alert counts in patient_list.py metrics row. Use existing `st.metric()` pattern with `n_amostral` help text. |
| EXP-01 | Exportacao CSV com todos os campos clinicos (JOIN completo) | Use `filtered_df.to_csv(index=False)` passed to `st.download_button`. All clinical fields already present in `load_merged_df()`. |
| EXP-02 | Exportacao Excel com todos os campos clinicos | Use `filtered_df.to_excel()` via `BytesIO` buffer. openpyxl 3.1.5 already installed. |
| EXP-03 | Exportacao respeita filtros aplicados (exporta apenas dados filtrados) | Export page must call `apply_sidebar_filters(df)` before export, same pattern as analytics.py and patient_list.py. |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- **Stack**: Streamlit only -- no framework migration
- **Data**: Read-only -- dashboard does not modify data
- **Compatibility**: Maintain existing directory structure (config/, core/, dashboard/, scraper/)
- **Naming**: Snake_case functions, PascalCase classes, Portuguese domain terms
- **Imports**: Absolute imports (`from dashboard.components.X import Y`)
- **No tests exist**: No test infrastructure in the project

## Standard Stack

### Core (already installed, no additions needed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.45.1 | Dashboard framework | Already in use |
| pandas | 2.2.3 | DataFrame manipulation, CSV export | Already in use |
| openpyxl | 3.1.5 | Excel (.xlsx) export engine | Already in requirements.txt |

### No New Dependencies

This phase requires zero new packages. Everything is already available.

## Architecture Patterns

### Project Structure (additions only)
```
dashboard/
  components/
    alerts.py          # NEW: alert logic (compute_alerts, alert columns)
    filters.py         # EXISTING: reused for export filtering
    charts.py          # EXISTING: unchanged
    patient_card.py    # EXISTING: unchanged
  pages/
    patient_list.py    # MODIFY: add alert flag column + alert metrics
    patient_detail.py  # MODIFY: add alert banner for flagged patients
    export.py          # REWRITE: replace stub with full export page
```

### Pattern 1: Alert Computation as Pure Functions

**What:** Compute alert flags as DataFrame columns via a pure function in `alerts.py`, not inline in pages.
**When to use:** Whenever alert logic needs to be shared across patient_list.py (flag column) and patient_detail.py (banner) and the metrics panel (count).
**Example:**
```python
# dashboard/components/alerts.py
import pandas as pd

def compute_alerts(df: pd.DataFrame) -> pd.DataFrame:
    """Add alert boolean columns to DataFrame. Non-destructive (returns copy)."""
    df = df.copy()

    # ALERT-01: ECOG >= 3
    ecog_numeric = pd.to_numeric(df["ecog"], errors="coerce")
    df["alert_ecog"] = ecog_numeric >= 3

    # ALERT-02: Incomplete data (parse failed or partial extraction)
    df["alert_incomplete"] = (
        (df["parse_status"] != "success") |
        (df["extraction_status"].isin(["PARTIAL", "ERROR"]))
    )

    # Combined: any alert active
    df["has_alert"] = df["alert_ecog"].fillna(False) | df["alert_incomplete"].fillna(False)

    return df
```

### Pattern 2: Export with Filter Respect

**What:** Export page loads full df, applies sidebar filters (same as other pages), then exports only the filtered subset.
**When to use:** For EXP-03 compliance.
**Example:**
```python
# dashboard/pages/export.py
import io
import streamlit as st
import pandas as pd
from dashboard.data_layer import load_merged_df
from dashboard.components.filters import apply_sidebar_filters

df = load_merged_df()
filtered_df = apply_sidebar_filters(df)

st.markdown(f"**{len(filtered_df)}** pacientes para exportar")

# CSV download
csv_data = filtered_df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download CSV",
    data=csv_data,
    file_name="pacientes_clinicos.csv",
    mime="text/csv",
)

# Excel download
buffer = io.BytesIO()
filtered_df.to_excel(buffer, index=False, engine="openpyxl")
st.download_button(
    "Download Excel",
    data=buffer.getvalue(),
    file_name="pacientes_clinicos.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
```

### Pattern 3: Visual Alert Flags in Patient List

**What:** Add a visual indicator column to the patient list dataframe showing alert status.
**When to use:** ALERT-01 and ALERT-02 in the patient list.
**Example:**
```python
# In patient_list.py, after compute_alerts(filtered_df)
# Option A: emoji column
def alert_icon(row):
    flags = []
    if row.get("alert_ecog"):
        flags.append("ECOG")
    if row.get("alert_incomplete"):
        flags.append("Incompleto")
    return ", ".join(flags) if flags else ""

display_df["Alertas"] = filtered_df.apply(alert_icon, axis=1)
```

### Pattern 4: Alert Banner on Detail Page

**What:** Show a colored warning at the top of the patient detail when the patient has active alerts.
**When to use:** ALERT-01 and ALERT-02 on the detail page.
**Example:**
```python
# In patient_detail.py
ecog_val = pd.to_numeric(patient["ecog"], errors="coerce")
if pd.notna(ecog_val) and ecog_val >= 3:
    st.warning(f"ECOG {int(ecog_val)} - Paciente com performance status comprometido")

parse_status = patient.get("parse_status")
extraction_status = patient.get("extraction_status")
if parse_status != "success" or extraction_status in ("PARTIAL", "ERROR"):
    st.warning("Dados incompletos - parse parcial ou falho")
```

### Anti-Patterns to Avoid

- **Separate SQL query for alerts:** Do NOT write a new SQL query for alert data. Use the existing `load_merged_df()` and compute alerts in Python. The dataset is ~900 rows -- no performance concern.
- **Stateful alert tracking:** Do NOT store alert state in the database. Alerts are computed on-the-fly from existing fields. This keeps the dashboard read-only.
- **Export without filters:** Do NOT create a separate "export all" path. Always pipe through `apply_sidebar_filters()` so the user sees exactly what they will export. If no filters are active, the full dataset is exported naturally.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Excel export | Custom Excel writer | `df.to_excel(engine="openpyxl")` | openpyxl handles formatting, encoding, sheet naming |
| CSV encoding | Manual encoding logic | `df.to_csv().encode("utf-8")` | Pandas handles all edge cases (commas in fields, newlines, etc.) |
| ECOG string-to-int | Manual string parsing | `pd.to_numeric(df["ecog"], errors="coerce")` | Handles "0", "1", "2", "3", "4", None, empty strings safely |
| File download | Custom HTTP response | `st.download_button(data=bytes)` | Streamlit handles browser download dialog |

## Common Pitfalls

### Pitfall 1: ECOG is stored as string, not integer
**What goes wrong:** Comparison `ecog >= 3` fails or gives wrong results on string column.
**Why it happens:** The `ecog` column comes from PDF parsing as string. Values may be "0", "1", "2", "3", "4", None, or even "PS 2".
**How to avoid:** Always use `pd.to_numeric(df["ecog"], errors="coerce")` before comparison. The `errors="coerce"` turns unparseable values to NaN instead of raising.
**Warning signs:** Alert count shows 0 when it should not, or TypeError in logs.

### Pitfall 2: Multiple st.download_button on same page
**What goes wrong:** Streamlit re-renders the page on each button click, which can cause the other download to trigger or data to be regenerated.
**Why it happens:** Each `st.download_button` is a form submit in Streamlit. The `data` parameter must be pre-computed (not lazy).
**How to avoid:** Pre-compute both CSV and Excel bytes before rendering the buttons. Use unique `key` parameters for each button.
**Warning signs:** Wrong file downloads, or page flickers on download.

### Pitfall 3: BytesIO buffer position for Excel
**What goes wrong:** Excel download produces empty or corrupt file.
**Why it happens:** After `df.to_excel(buffer)`, the buffer position is at the end. `buffer.getvalue()` works (reads all), but `buffer.read()` would return empty bytes.
**How to avoid:** Use `buffer.getvalue()` (not `buffer.read()`) or call `buffer.seek(0)` before `.read()`.
**Warning signs:** Downloaded .xlsx file is 0 bytes or fails to open.

### Pitfall 4: NaN propagation in alert boolean columns
**What goes wrong:** `df["alert_ecog"]` contains NaN instead of False for patients without ECOG data.
**Why it happens:** `pd.to_numeric` returns NaN for missing values, and `NaN >= 3` is NaN (not False).
**How to avoid:** Use `.fillna(False)` on boolean alert columns, or explicitly handle NaN: `(ecog_numeric >= 3).fillna(False)`.
**Warning signs:** Alert count includes NaN rows, or display shows "nan" in alert column.

### Pitfall 5: Sidebar filters not appearing on export page
**What goes wrong:** Export page exports all data regardless of user intent.
**Why it happens:** `apply_sidebar_filters()` renders widgets in the sidebar. If not called, no filter widgets appear and no filtering happens.
**How to avoid:** Import and call `apply_sidebar_filters(df)` in export.py exactly as done in patient_list.py and analytics.py.
**Warning signs:** Export page has no sidebar filters visible.

## Code Examples

### Complete Export Page Pattern
```python
"""Export page - CSV and Excel export with full clinical data."""

import io
from datetime import datetime

import streamlit as st

from dashboard.data_layer import load_merged_df, n_amostral
from dashboard.components.filters import apply_sidebar_filters
from dashboard.components.alerts import compute_alerts

st.header("Exportar Dados")

df = load_merged_df()

if df.empty:
    st.warning("Nenhum paciente extraido ainda.")
    st.stop()

filtered_df = apply_sidebar_filters(df)
filtered_df = compute_alerts(filtered_df)

# Show count so user knows what will be exported
st.markdown(f"**{len(filtered_df)}** pacientes serao exportados")

# Columns to export (exclude internal alert booleans)
export_cols = [c for c in filtered_df.columns if not c.startswith("alert_") and c != "has_alert"]
export_df = filtered_df[export_cols]

# Pre-compute both formats
timestamp = datetime.now().strftime("%Y%m%d_%H%M")
csv_bytes = export_df.to_csv(index=False).encode("utf-8")

excel_buffer = io.BytesIO()
export_df.to_excel(excel_buffer, index=False, engine="openpyxl")
excel_bytes = excel_buffer.getvalue()

# Download buttons
col1, col2 = st.columns(2)
with col1:
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name=f"pacientes_{timestamp}.csv",
        mime="text/csv",
        key="download_csv",
    )
with col2:
    st.download_button(
        "Download Excel",
        data=excel_bytes,
        file_name=f"pacientes_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="download_excel",
    )
```

### Alert Metrics Integration Pattern
```python
# In patient_list.py metrics row, add alert counts
alerted_df = compute_alerts(filtered_df)
ecog_alerts = int(alerted_df["alert_ecog"].sum())
incomplete_alerts = int(alerted_df["alert_incomplete"].sum())

# Add to existing metrics row or create a secondary row
st.metric("Alertas ECOG>=3", ecog_alerts, help=n_amostral(ecog_alerts, total))
st.metric("Dados Incompletos", incomplete_alerts, help=n_amostral(incomplete_alerts, total))
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `st.experimental_data_editor` | `st.dataframe` with `on_select` | Streamlit 1.35+ | Row selection pattern used in patient_list already works |
| `st.download_button` (basic) | Same API, stable | Streamlit 1.0+ | No changes needed, API is mature |

**No deprecated patterns apply to this phase.** The Streamlit APIs for `st.download_button`, `st.metric`, `st.warning`, and `st.dataframe` are all stable in v1.45.1.

## Open Questions

1. **Alert threshold for ECOG**
   - What we know: Requirements say ECOG >= 3. This is clinically meaningful (ECOG 3 = capable of limited self-care, confined to bed/chair >50% of waking hours).
   - What's unclear: Whether user wants configurable threshold or hardcoded 3.
   - Recommendation: Hardcode >= 3 as per requirement. Easy to make configurable later with `st.sidebar.slider`.

2. **Definition of "incomplete data" for ALERT-02**
   - What we know: `parse_status` can be "success", "error", or null. `extraction_status` can be PENDING, SUCCESS, PARTIAL, ERROR.
   - What's unclear: Exact criteria. Is a patient with no PDF (extraction_status=PENDING) "incomplete"?
   - Recommendation: Flag as incomplete if `parse_status != "success"` (covers error, null, and patients without clinical data parsed). This is the broadest useful definition.

3. **Export column selection**
   - What we know: Requirements say "todos os campos clinicos (JOIN completo)".
   - What's unclear: Whether to include internal fields like `parse_status`, `parse_notes`, `extraction_status`.
   - Recommendation: Include all fields from the JOIN. The oncologist can filter columns in Excel. Keep it complete as specified.

## Sources

### Primary (HIGH confidence)
- Codebase inspection: `dashboard/data_layer.py`, `dashboard/pages/export.py` (stub), `dashboard/pages/patient_list.py`, `dashboard/components/filters.py`
- Installed versions verified: streamlit 1.45.1, pandas 2.2.3, openpyxl 3.1.5

### Secondary (HIGH confidence)
- Streamlit `st.download_button` API: stable since v1.0, no breaking changes
- Pandas `to_csv` / `to_excel` with openpyxl engine: standard, well-documented

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries already installed and in use
- Architecture: HIGH - follows exact patterns established in Phases 1-3
- Pitfalls: HIGH - based on direct codebase inspection (ECOG as string confirmed in data_layer.py query)

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable stack, no moving parts)
