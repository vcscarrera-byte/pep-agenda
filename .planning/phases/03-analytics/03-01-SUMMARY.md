---
phase: 03-analytics
plan: 01
subsystem: ui
tags: [plotly, streamlit, charts, analytics, clinical-data]

# Dependency graph
requires:
  - phase: 01-data-foundation-navigation
    provides: data_layer.py with load_merged_df() and n_amostral()
  - phase: 02-clinical-views
    provides: component patterns (filters.py, patient_card.py)
provides:
  - 7 chart builder functions in dashboard/components/charts.py
  - top_n_with_outros grouping helper
  - render_metrics_row with N amostral transparency
affects: [03-analytics plan 02 (analytics page assembly)]

# Tech tracking
tech-stack:
  added: [plotly>=5.20]
  patterns: [pure-function chart builders (DataFrame in, Figure out), None-return for empty data]

key-files:
  created: [dashboard/components/charts.py]
  modified: [requirements.txt]

key-decisions:
  - "Used px.colors.diverging.RdYlGn_r for ECOG color scale (red=high=worse prognosis)"
  - "Plotly 5.x kept (already installed), not upgraded to 6.x to avoid breaking changes"

patterns-established:
  - "Chart builder pattern: pure function takes DataFrame, returns Figure or None"
  - "N amostral in every chart title via n_amostral() from data_layer"
  - "top_n_with_outros for long-tail category grouping"

requirements-completed: [ANAL-01, ANAL-02, ANAL-03, ANAL-04, ANAL-05, ANAL-06]

# Metrics
duration: 2min
completed: 2026-03-30
---

# Phase 3 Plan 1: Chart Builders Summary

**7 Plotly chart builder functions (CID, ECOG, staging, Gleason, convenio) plus metrics row and top-N grouping helper, all with N amostral and empty-data guards**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-30T14:02:32Z
- **Completed:** 2026-03-30T14:04:33Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Created charts.py module with 5 Plotly chart functions, 1 metrics row renderer, and 1 helper
- All chart functions are pure (DataFrame in, Figure or None out) with graceful empty-data handling
- N amostral displayed in every chart title for data transparency
- Gleason values cleaned of whitespace/newlines with clinical ordering (3+3 to 5+5)
- ECOG sorted numerically (0-4) with red-to-green color scale for clinical prognosis
- plotly>=5.20 declared in requirements.txt

## Task Commits

Each task was committed atomically:

1. **Task 1: Create charts.py with all chart builder functions and metrics row** - `804921b` (feat)
2. **Task 2: Add plotly to requirements.txt** - `a3aa299` (chore)

## Files Created/Modified
- `dashboard/components/charts.py` - 7 exported functions: chart builders, metrics row, top-N helper
- `requirements.txt` - Added plotly>=5.20 dependency declaration

## Decisions Made
- Used `px.colors.diverging.RdYlGn_r` for ECOG (plan suggested sequential which doesn't exist; diverging has the right red-yellow-green scale)
- Kept Plotly 5.24.1 as-is (per research recommendation), declared >=5.20 floor in requirements

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed color scale module path for ECOG chart**
- **Found during:** Task 1 (charts.py creation)
- **Issue:** Plan specified `px.colors.sequential.RdYlGn_r` but RdYlGn_r is in `px.colors.diverging`, not sequential
- **Fix:** Changed to `px.colors.diverging.RdYlGn_r`
- **Files modified:** dashboard/components/charts.py
- **Verification:** All chart imports and tests pass
- **Committed in:** 804921b (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Trivial color module path correction. No scope change.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All chart functions ready for consumption by analytics.py page (Plan 02)
- Pattern established: `st.plotly_chart(chart_fn(df), use_container_width=True)`
- Metrics row callable directly: `render_metrics_row(df)`

---
*Phase: 03-analytics*
*Completed: 2026-03-30*
