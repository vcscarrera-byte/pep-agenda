---
phase: 04-alerts-export
plan: 01
subsystem: ui
tags: [streamlit, alerts, export, csv, excel, pandas, openpyxl]

requires:
  - phase: 03-analytics
    provides: charts.py, filters.py, data_layer.py with load_merged_df
provides:
  - compute_alerts() pure function for clinical alert flags
  - Alert metrics (ECOG>=3, Dados Incompletos) in patient list
  - Alert warning banners in patient detail page
  - Full CSV and Excel export with filter respect
affects: []

tech-stack:
  added: []
  patterns: [alert computation as pure DataFrame function, export with filter pipeline]

key-files:
  created: [dashboard/components/alerts.py]
  modified: [dashboard/pages/patient_list.py, dashboard/pages/patient_detail.py, dashboard/pages/export.py]

key-decisions:
  - "ECOG threshold hardcoded at >= 3 (clinically meaningful, easy to make configurable later)"
  - "Incomplete data = parse_status != success OR extraction_status in PARTIAL/ERROR"
  - "Export includes all JOIN columns except internal alert booleans"

patterns-established:
  - "Alert computation as pure function: DataFrame in, DataFrame with boolean columns out"
  - "Export pipeline: load -> filter -> compute alerts -> exclude internals -> download"

requirements-completed: [ALERT-01, ALERT-02, ALERT-03, EXP-01, EXP-02, EXP-03]

duration: 2min
completed: 2026-03-30
---

# Phase 4 Plan 01: Alerts + Export Summary

**Clinical alert flags (ECOG>=3, incomplete data) in patient list and detail pages, plus CSV/Excel export respecting sidebar filters**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-30T17:58:44Z
- **Completed:** 2026-03-30T18:01:00Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Alert computation as reusable pure function in alerts.py (ECOG>=3, incomplete data flags)
- Patient list shows Alertas column and alert count metrics in metrics row
- Patient detail shows st.warning banners for flagged patients at page top
- Full export page with CSV and Excel download, timestamped filenames, sidebar filter respect

## Task Commits

Each task was committed atomically:

1. **Task 1: Create alerts.py and integrate alert flags into patient list and detail** - `ee6c1a0` (feat)
2. **Task 2: Implement full export page with CSV and Excel download** - `e44bc40` (feat)

## Files Created/Modified
- `dashboard/components/alerts.py` - Pure function compute_alerts() adding alert boolean columns
- `dashboard/pages/patient_list.py` - Alert metrics row + Alertas column in table
- `dashboard/pages/patient_detail.py` - Warning banners for ECOG>=3 and incomplete data
- `dashboard/pages/export.py` - Full CSV/Excel export with filter respect and column preview

## Decisions Made
- ECOG threshold hardcoded at >= 3 (clinically meaningful: confined to bed/chair >50% of waking hours)
- Incomplete data defined as parse_status != "success" OR extraction_status in ("PARTIAL", "ERROR")
- Export includes all columns from JOIN except internal alert booleans (alert_ecog, alert_incomplete, has_alert, alertas)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All Phase 4 requirements complete
- Dashboard fully functional: list, detail, analytics, alerts, export
- Future: medication search filter and temporal timeline remain as potential enhancements

---
*Phase: 04-alerts-export*
*Completed: 2026-03-30*
