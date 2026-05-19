# Project Research Summary

**Project:** PEP Pacientes - Dashboard Clinico
**Domain:** Clinical oncology patient panel dashboard (single-physician, read-only, local Streamlit app)
**Researched:** 2026-03-30
**Confidence:** HIGH

## Executive Summary

PEP Pacientes is a single-physician clinical oncology dashboard built on an existing Streamlit + SQLite stack. The application already scrapes patient data from the PEP EMR and parses consultation PDFs into a 30+ field ClinicalData model. The core problem this milestone solves is that all parsed data exists in the database but is invisible to the user — the current dashboard shows only contact information. The recommended approach is to surface this clinical data through a structured multi-page Streamlit app (st.navigation + st.Page) with Plotly charts, without introducing new dependencies beyond plotly and upgrading Streamlit to >=1.55.

The data layer is the critical foundation. Before any visualization work, two database-level issues must be resolved: duplicate clinical records (no unique constraint on `paciente_id + data_consulta`) that inflate all aggregations, and misconfigured caching (`@st.cache_resource` on DataFrames) that serves stale data after extraction. Once the data layer is clean, the build order follows a clear dependency chain: foundation (data_layer.py, router refactor, normalization) -> primary views (patient list with clinical columns, clinical detail view) -> analytics (CID distribution, ECOG, staging charts with filters) -> advanced features (data completeness, alertas, enriched export).

The most significant ongoing risk is data quality, not architecture. With a 61% parse success rate, every metric displayed must show its sample size (N=X/851). CID codes inferred from keyword matching have no negation detection, meaning "no evidence of prostate cancer" gets coded as C61 — all CID-based analytics must carry a confidence indicator distinguishing "pdf_explicit" from "keyword_inferred" codes. These are not deferred concerns: they must be designed into the data layer and every chart from the start.

## Key Findings

### Recommended Stack

The existing stack (Python 3.12, Streamlit, pandas, SQLAlchemy, SQLite, openpyxl) is appropriate and should be retained. The only new dependency is **Plotly >=6.6.0** as the charting library. Streamlit should be upgraded to **>=1.55** to unlock st.navigation (multipage router), st.badge (status indicators), and richer st.column_config formatting for dataframes. Pandas must be pinned to **>=2.0,<3.0** to avoid breaking changes introduced in pandas 3.0 (Copy-on-Write semantics, string dtype by default). No third-party Streamlit components (aggrid, extras, plotly-events) are needed at this scale (~900 patients).

**Core technologies:**
- Streamlit >=1.55: Dashboard framework — upgrade unlocks st.navigation multipage, st.badge, column_config
- Plotly >=6.6.0: Interactive charts — bar, pie, histogram, sunburst, treemap with built-in hover tooltips
- pandas >=2.0,<3.0: DataFrame manipulation — pin below 3.0, conservative until codebase is validated
- SQLAlchemy >=2.0: Database access — use pd.read_sql() for dashboard queries instead of ORM iteration
- openpyxl: Excel export — already in use, retain for enriched clinical data export

### Expected Features

The data model contains 30+ clinical fields already parsed. The dashboard must surface them through a layered feature set: table stakes first (data is usable), differentiators second (data is analytically valuable).

**Must have (table stakes):**
- Patient table with clinical columns — JOIN between patients and clinical_data is the foundation; without it nothing else works
- Clinical detail view per patient — structured display of all parsed fields; this is the primary value proposition
- Clinical metrics cards — total patients, with CID, with staging, with ECOG, parse success rate
- CID distribution chart — first analytics view; understand case mix at a glance
- Clinical filters: CID and convenio — the two most common clinical queries
- Enriched export (CSV/Excel) — all clinical fields included, not just contact data
- ECOG distribution chart — performance status distribution; identifies patients needing attention

**Should have (differentiators):**
- Staging distribution by CID — case mix analysis per cancer type; requires staging normalization
- Advanced filters: ECOG range, Gleason multiselect, staging, medicamento text search
- Data completeness dashboard — heatmap showing which fields are populated; identifies gaps
- Alertas/flags — color-coded indicators for ECOG >= 3, missing CID, parse errors
- Quick global patient search — type-ahead across name, CID, prontuario
- Gleason distribution — prostate-only (CID C61) chart; key for urologic oncology

**Defer (v2+):**
- Treatment timeline / Gantt chart — data is single-snapshot per patient; wait for multi-consultation extraction
- Lab trend graphs — longitudinal trends require multiple consultation data points
- Drug interaction checking — out of scope; this is a viewer, not a prescribing system
- Predictive analytics / ML — 901 patients with single-snapshot data is insufficient
- FHIR / mCODE export — no consuming system expects it yet
- Embedded PDF viewer — Streamlit cannot render PDFs natively; workarounds are fragile

### Architecture Approach

The architecture follows a strict layered pattern: SQLite -> PatientRepository -> data_layer.py (cached) -> st.session_state -> Pages -> Components -> UI. Data flows down only; pages never write to the database and components never access the repository directly. The multipage structure uses st.navigation (not the legacy pages/ directory) with three groups: Pacientes (list + detail), Analise (analytics + timeline), Dados (export). All data access is centralized in a single `dashboard/data_layer.py` file with `@st.cache_data(ttl=300)` for DataFrames and `@st.cache_resource` for the repository singleton. Components are pure functions (not classes), consistent with Streamlit's rerun execution model.

**Major components:**
1. `dashboard/data_layer.py` — Cached data loading; load_patients_df(), load_clinical_df(), load_merged_df(); single source of truth for all pages
2. `dashboard/app.py` (Router) — st.navigation registration, shared sidebar frame, page_config; replaces current monolithic file
3. `dashboard/pages/patient_list.py` — Main landing page; searchable/filterable patient table; session_state drives patient selection
4. `dashboard/pages/patient_detail.py` — Full clinical view per patient using session_state["selected_patient_id"]
5. `dashboard/pages/analytics.py` — Population-level Plotly charts; CID, staging, ECOG, Gleason, convenio distributions
6. `dashboard/pages/export.py` — Enriched CSV/Excel export using merged DataFrame from data_layer
7. `dashboard/components/filters.py` — Reusable sidebar filter widgets shared across pages
8. `dashboard/components/charts.py` — Plotly chart builder functions
9. `dashboard/components/patient_card.py` — Clinical data rendering for the detail view

### Critical Pitfalls

1. **Stale cache after extraction** — `@st.cache_resource` on DataFrames never invalidates; fix by using `@st.cache_data(ttl=300)` for DataFrames and add a "Recarregar dados" button that calls `st.cache_data.clear()`. Must be addressed in Phase 1.

2. **Duplicate clinical records inflate all aggregations** — No unique constraint on `(paciente_id, data_consulta)`. Re-parsing the same PDF creates duplicate rows; CID distribution could show 1,700 entries for 851 patients. Fix: add UniqueConstraint and run a one-time deduplication migration before any visualization work.

3. **CID keyword inference produces wrong diagnoses** — Regex patterns match keywords with no negation detection; "no evidence of prostate cancer" codes as C61. Add `cid_source` field ("pdf_explicit" vs "keyword_inferred") and display confidence indicators on all CID charts. Never show inferred CIDs as definitive.

4. **Partial parse data treated as complete** — 39% of records have `parse_status = 'partial'` or 'error'. Pandas `mean()` and `value_counts()` silently drop NaN. Every metric and chart must show N alongside the value: "ECOG medio: 1.2 (N=340/851)". Design this into every chart from the start.

5. **CID/staging normalization gap** — Parser stores raw values: "C61", "c61", "C61 ", "C 61" are all different string values. Filters built on raw values will miss records. Build a normalization layer (strip whitespace, uppercase, extract code-only) before constructing any filter dropdowns.

## Implications for Roadmap

Based on research, the architecture and pitfalls converge on a clear 4-phase structure with hard dependencies between phases.

### Phase 1: Data Layer Foundation
**Rationale:** Everything depends on a clean, correctly-cached data layer. Two critical bugs (stale cache, duplicate records) make all analytics unreliable until fixed. Data normalization must precede filters. This is the only phase with no external dependencies — it can start immediately.
**Delivers:** Correct, deduplicated, cached clinical data accessible by all dashboard pages; normalized CID/staging/date values; cid_source confidence tracking
**Addresses:** Enriched export (table stakes — same merged DataFrame)
**Avoids:** Pitfalls 1 (stale cache), 2 (duplicate records), 7 (CID normalization), 11 (date format inconsistency)
**Stack used:** SQLAlchemy migration (UniqueConstraint), pd.read_sql(), @st.cache_data, data_layer.py

### Phase 2: Primary Clinical Views
**Rationale:** Patient list with clinical columns and clinical detail view are the core value proposition. They validate that the data layer works correctly and establish the session_state pattern for cross-page navigation. These views have the most direct clinical utility and must come before analytics.
**Delivers:** Patient table with CID, staging, ECOG, convenio columns; clinical detail view (structured 2-column layout with tabs for Overview / Labs+Vitals / Evolution+Plan); global patient search replacing selectbox picker
**Addresses:** Clinical detail view, patient table with clinical columns, clinical metrics cards, clinical filters (CID, convenio) — all table stakes
**Avoids:** Pitfall 5 (information overload — use tabs and 3-second rule), Pitfall 6 (JSON as raw strings — build formatters), Pitfall 9 (selectbox does not scale — use text search + filtered table)
**Architecture:** pages/patient_list.py, pages/patient_detail.py, components/filters.py, components/patient_card.py

### Phase 3: Analytics and Charts
**Rationale:** Analytics build on the data layer and filters established in Phases 1-2. Can be partially developed in parallel with Phase 2 but depends on Phase 1 being complete. CID distribution and ECOG charts are table stakes; staging distribution and Gleason are differentiators.
**Delivers:** CID distribution chart, ECOG distribution chart, staging distribution by CID, Gleason distribution (prostate-only), convenio analytics, data completeness heatmap — all with N indicators and cid_source confidence
**Addresses:** CID distribution, ECOG distribution (table stakes); staging by CID, Gleason distribution (differentiators)
**Avoids:** Pitfall 3 (CID inference errors — show confidence indicators), Pitfall 8 (partial data bias — show N on every metric)
**Stack used:** Plotly >=6.6.0, components/charts.py, pages/analytics.py

### Phase 4: Advanced Features and Export
**Rationale:** Alertas, data completeness dashboard, and advanced filters (ECOG range, Gleason, medicamento search) build on the foundation established in all prior phases. Export enrichment requires the merged DataFrame from Phase 1 and the normalization work from Phase 1. These are differentiators, not table stakes.
**Delivers:** Alertas/flags system (ECOG >= 3, missing CID, parse errors); advanced multi-dimensional filters; enriched CSV/Excel export with format options (resumido vs completo); data completeness dashboard
**Addresses:** Alertas/flags, advanced filters, BMI/vitals overview (differentiators); enriched export (table stakes, carried from Phase 1)
**Avoids:** Pitfall 10 (Excel character limits — truncate long text fields, offer format options), Pitfall 12 (state loss on navigation — persist filters in session_state)

### Phase Ordering Rationale

- Phase 1 must come first: two existing bugs (stale cache, duplicate records) make the database unreliable as a data source. No visualization built on corrupted data is trustworthy.
- Phase 2 before Phase 3: patient list and detail views validate the data layer with simpler data access patterns before committing to the analytics architecture.
- Phase 3 can start while Phase 2 is in progress: analytics only needs data_layer.py (Phase 1), not the patient detail view. But sequencing them simplifies state management validation.
- Phase 4 last: alertas and advanced filters are the most complex features and build on patterns from all prior phases.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 3:** CID hierarchy normalization for sunburst charts — CID chapter grouping logic is domain-specific and may need validation against the Brazilian ICD-10 structure (CID-10)
- **Phase 4:** Medicamento text search — `medicamentos_em_uso` is free-text; fuzzy matching options (difflib, rapidfuzz) need evaluation for Brazilian drug name variations

Phases with standard patterns (skip research-phase):
- **Phase 1:** Well-documented SQLAlchemy migration pattern + Streamlit caching docs are authoritative
- **Phase 2:** Standard Streamlit multipage + session_state patterns; all official API docs available
- **Phase 3:** Plotly Express chart types are fully documented; no novel patterns needed

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Verified via official Streamlit 2026 release notes, Plotly 6.6.0 on PyPI, pandas 3.0 breaking changes documented |
| Features | HIGH | Derived directly from existing ClinicalData model (30+ fields confirmed in codebase) + oncology domain standards (mCODE, Flatiron) |
| Architecture | HIGH | All patterns from official Streamlit docs (st.navigation, st.cache_data, session_state); no third-party speculation |
| Pitfalls | HIGH | Critical pitfalls 1-2 are confirmed existing bugs (documented in project CONCERNS.md); pitfalls 3-12 backed by clinical informatics literature |

**Overall confidence:** HIGH

### Gaps to Address

- **Staging normalization logic:** The parser stores raw staging strings (TNM, Roman numerals, mixed formats). The exact normalization rules for mapping TNM to stage groups need to be defined during Phase 1 planning, ideally with the physician's input on which groupings are clinically meaningful.
- **CID keyword inference accuracy:** The actual false-positive rate of the current `_CID_KEYWORDS` regex patterns is unknown. Before Phase 3, a manual spot-check of 20-30 records (comparing inferred CID to PDF text) is recommended to calibrate confidence thresholds.
- **Parse success rate breakdown:** The 61% success rate is an aggregate. It is unknown whether failures are concentrated in specific consultation types, physicians, or PDF formats. This affects how much of the clinical data is actually usable for analytics.

## Sources

### Primary (HIGH confidence)
- Streamlit 2026 Release Notes (docs.streamlit.io) — v1.55.0 features: st.navigation, st.badge, column_config
- Streamlit Multipage Apps Docs (docs.streamlit.io) — st.Page and st.navigation API
- Streamlit Caching Overview (docs.streamlit.io) — cache_data vs cache_resource behavior, TTL
- Plotly PyPI (pypi.org/project/plotly/) — v6.6.0 current, Narwhals integration
- Pandas 3.0 What's New (pandas.pydata.org) — Copy-on-Write breaking changes
- Project CONCERNS.md — duplicate clinical records, N+1 session creation, regex fragility (first-party)
- Existing codebase: core/pdf_parser.py, core/database.py, dashboard/app.py — feature availability confirmed

### Secondary (MEDIUM confidence)
- ICD Coding Reliability in Observational Studies (PMC11528819) — 70% baseline physician coding accuracy
- Healthcare Dashboard UX Best Practices (Sidekick Interactive) — 3-second rule, visual hierarchy
- JMIR Scoping Review: Clinical Dashboards (medinform.jmir.org 2022) — end-user contextual needs
- Integrated oncology operational dashboard (JCO / ASCO) — dashboard feature patterns

### Tertiary (LOW confidence — needs validation)
- mCODE standard (HL7/ASCO) — informed which clinical elements are standard; FHIR export deferred to v2+
- Flatiron OncoEMR feature set — reference for oncology EMR capabilities; used to scope anti-features

---
*Research completed: 2026-03-30*
*Ready for roadmap: yes*
