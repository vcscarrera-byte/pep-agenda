# Domain Pitfalls

**Domain:** Clinical oncology data dashboard (Streamlit + SQLite, ~851 patients)
**Researched:** 2026-03-30

## Critical Pitfalls

Mistakes that cause rewrites, data corruption, or unusable dashboards.

### Pitfall 1: Stale Cache Serving Old Data After Extraction

**What goes wrong:** The current dashboard uses `@st.cache_resource` on the `PatientRepository` singleton. After running a new extraction, the dashboard continues showing old data because the cached repository (and any cached DataFrames) are never invalidated. The user re-extracts 50 patients, refreshes the browser, and sees the same old numbers.

**Why it happens:** `st.cache_resource` caches the object globally across all sessions and reruns. It has no awareness of database changes. Unlike `st.cache_data`, it does not copy data -- it returns the same object. Without `ttl` or manual `clear()`, data is stale until the Streamlit process restarts.

**Consequences:** Clinician loses trust in the dashboard. Starts checking data manually in the database. Defeats the purpose of the tool.

**Prevention:**
- Use `@st.cache_data(ttl=300)` for DataFrame-returning functions, not `@st.cache_resource`
- Add a "Recarregar dados" button that calls `st.cache_data.clear()`
- Keep `@st.cache_resource` only for the repository/engine singleton (connection object, not data)
- Load clinical data via a separate cached function with its own TTL

**Detection:** After extraction, open dashboard and check if patient count matches `SELECT COUNT(*) FROM patients`. If different, cache is stale.

**Phase:** Address in Phase 1 (foundation) before adding any clinical data views.

---

### Pitfall 2: Duplicate Clinical Records Inflating All Aggregations

**What goes wrong:** The `ClinicalDataDB` table has no unique constraint on `(paciente_id, data_consulta)`. Re-parsing the same PDF creates duplicate rows. Every chart, count, and filter in the dashboard double-counts patients. CID distribution shows 1,700 entries for 851 patients.

**Why it happens:** Already documented in CONCERNS.md. The `upsert_clinical_data` method only checks for existing records by `paciente_id` alone (first match), but if duplicates already exist from past runs, the SELECT returns the first one and leaves the rest. No deduplication on historical data.

**Consequences:** All analytics become meaningless. "60% of patients have prostate cancer" might actually be 30%. Export files contain duplicates that corrupt downstream analysis.

**Prevention:**
- Add unique constraint: `UniqueConstraint('paciente_id', 'data_consulta')` on `ClinicalDataDB`
- Run a one-time deduplication migration before building the dashboard: keep the row with the most non-null fields per `(paciente_id, data_consulta)` pair
- Add a data quality metric on the dashboard: "X pacientes, Y registros clinicos (ratio should be ~1.0)"

**Detection:** `SELECT paciente_id, COUNT(*) as n FROM clinical_data GROUP BY paciente_id HAVING n > 1` -- if this returns rows, duplicates exist.

**Phase:** Must be fixed in Phase 1 (data layer) before any visualization work.

---

### Pitfall 3: CID Inference by Keyword Produces Wrong Diagnoses

**What goes wrong:** The parser infers CID codes from keyword matching in free text (100+ regex patterns in `_CID_KEYWORDS`). A patient with "PSA initial 4.5, no evidence of prostate cancer" gets coded as C61 (prostate cancer) because the regex matches "PSA" and "próstata." The dashboard then shows this patient in the prostate cancer cohort.

**Why it happens:** Keyword-based CID inference has no negation detection. The regex `r"próstata|prostatectomia|PSA"` fires on any mention, regardless of clinical context. In oncology, physicians frequently mention ruled-out diagnoses, differential diagnoses, and negative findings. Research shows baseline physician ICD coding accuracy is only ~70%, and automated keyword matching is worse.

**Consequences:** CID distribution charts are unreliable. Filtering by diagnosis returns wrong patients. If data is exported for research or MAVI integration, incorrect CID codes propagate into downstream systems.

**Prevention:**
- Display CID data with a visible confidence indicator: "inferido" vs "documentado"
- Track `cid_source` field: "pdf_explicit" (CID was written in the PDF) vs "keyword_inferred"
- Add a "CID nao confirmado" filter so the clinician can review and correct inferred codes
- Long-term: use LLM-based parsing (Claude API) for CID extraction with context awareness
- Never present inferred CIDs as definitive in aggregated charts without a disclaimer

**Detection:** Compare inferred CID with the actual `historico_resumo` text. If the history mentions the keyword only in negative context ("sem evidencia de..."), the inference is wrong.

**Phase:** Phase 2 (clinical data views). Add confidence indicators before building CID distribution charts.

---

### Pitfall 4: Loading All 851 Patients + Clinical Data on Every Interaction

**What goes wrong:** Streamlit reruns the entire script on every widget interaction (filter change, tab click, patient selection). If the dashboard loads all patients and all clinical data into DataFrames on each rerun without proper caching, every click triggers 2 full-table SQL queries and DataFrame construction. With 851 patients and 30+ columns of clinical data, this adds 200-500ms per interaction.

**Why it happens:** Streamlit's execution model reruns top-to-bottom. The current `get_all_as_dataframe()` iterates all ORM objects and builds dicts manually (no SQL-level projection). Each repository method creates a new session. Combined with the `@st.cache_resource` issue (Pitfall 1), if caching is misconfigured, every rerun hits the database.

**Consequences:** Dashboard feels sluggish. Clinician waiting 1-2 seconds per click abandons the tool. At 5,000+ patients (future growth), becomes unusable.

**Prevention:**
- Cache DataFrames with `@st.cache_data(ttl=300)` -- this is safe for read-only data
- Use SQL-level queries for aggregations (e.g., `SELECT cid_codigo, COUNT(*) GROUP BY cid_codigo`) instead of loading all rows then doing `df.value_counts()`
- Use `pd.read_sql()` directly instead of ORM iteration for dashboard queries
- For patient detail view: query single patient by ID, not filter from full DataFrame
- Implement pagination for the patient table (50 per page)

**Detection:** Add `st.spinner()` around data loading. If spinners appear on every click, caching is broken.

**Phase:** Phase 1 (data layer optimization) and Phase 2 (dashboard views).

## Moderate Pitfalls

### Pitfall 5: Information Overload on Clinical Detail View

**What goes wrong:** Showing all 30+ clinical fields (CID, staging, Gleason, ECOG, Karnofsky, weight, height, BMI, BP, labs, imaging, medications, evolution, impression, plan) in a single flat view. The clinician cannot find the critical information within 3 seconds.

**Why it happens:** Developer instinct is to "show everything we have." But clinical dashboards research consistently shows that clinicians need visual hierarchy: critical data (diagnosis, staging, ECOG) prominent, supporting data (vitals, labs) in expandable sections, and narrative text (evolution, plan) in a separate tab.

**Prevention:**
- Apply the "3-second rule": diagnosis, staging, and performance status visible at a glance
- Use `st.tabs()` to separate: Overview | Labs/Vitals | Evolution/Plan | Raw PDF
- Use color coding for clinical severity: ECOG 3-4 in red, staging IV in red, normal values in green
- Use `st.expander()` for long text fields (evolution, medications, history)
- Show "data completeness" badge: "18/30 campos preenchidos" so the clinician knows what is missing

**Detection:** Ask a colleague to find a patient's staging in under 3 seconds. If they cannot, the layout needs work.

**Phase:** Phase 2 (clinical detail view design).

---

### Pitfall 6: JSON Fields Displayed as Raw Strings

**What goes wrong:** Several clinical fields are stored as JSON strings: `exames_lab`, `exames_imagem`, `antecedentes_familiares`. Displaying these as-is shows `'{"hemoglobina": "12.5", "leucocitos": "8000"}'` -- unreadable for a clinician.

**Why it happens:** The parser stores structured data as JSON text in SQLite (reasonable for storage). But the dashboard layer must deserialize and format these for display.

**Prevention:**
- Create a display layer that parses JSON fields into formatted tables or key-value pairs
- Use `json.loads()` with try/except (some entries may have malformed JSON from parse errors)
- For lab results: display as a table with reference ranges and out-of-range highlighting
- For imaging: display as a timeline or bulleted list
- Never show raw JSON to the user

**Detection:** Any field containing `{` or `[` rendered as plain text is a bug.

**Phase:** Phase 2 (clinical detail view).

---

### Pitfall 7: Filtering by CID/Staging Without Normalization

**What goes wrong:** Building filters for CID codes or staging without normalizing the data first. The parser may store CID as "C61", "c61", "C61 ", "C61 - Neoplasia maligna da prostata", or "C 61". Staging may appear as "IV", "4", "IIIA", "T3N1M0", "Estagio IV". A simple `df[df['cid_codigo'] == 'C61']` misses half the records.

**Why it happens:** PDF text extraction is inherently messy. The parser does some normalization but cannot catch all variations. Without a validation/normalization layer between storage and display, the dashboard inherits all parsing inconsistencies.

**Prevention:**
- Add a normalization function that runs at query time: strip whitespace, uppercase, extract code-only from compound strings
- For CID: normalize to pattern `^[A-Z]\d{2,3}$` (just the code, no description)
- For staging: map all variants to canonical forms (e.g., "IIIA", "T3N1M0" both map to "Stage III")
- Build filter dropdowns from normalized unique values, not raw column values
- Show the count next to each filter option: "C61 - Prostata (342)"

**Detection:** `SELECT DISTINCT cid_codigo FROM clinical_data ORDER BY cid_codigo` -- if you see duplicates differing only by case/whitespace/formatting, normalization is needed.

**Phase:** Phase 1 (data normalization layer) before building filters.

---

### Pitfall 8: Partial Parse Data Treated as Complete

**What goes wrong:** The parser has a 61% success rate. The remaining 39% have `parse_status = 'partial'` or `'error'`. If the dashboard shows "Average ECOG: 1.2" without noting that only 40% of patients have ECOG data, the statistic is misleading.

**Why it happens:** Aggregation functions (`mean()`, `value_counts()`) silently drop NaN values. Pandas `df['ecog'].mean()` computes over available values only. A chart title "ECOG Distribution" implies all patients, not a biased subset.

**Consequences:** Clinical decisions based on incomplete data. If sicker patients (ECOG 3-4) tend to have less structured PDFs (shorter visits, less documentation), the average ECOG is artificially low.

**Prevention:**
- Always show N alongside any aggregation: "ECOG medio: 1.2 (N=340/851)"
- Add a "Data Completeness" dashboard section showing per-field fill rates
- Color-code metrics by coverage: green (>80%), yellow (50-80%), red (<50%)
- For charts, include "Sem dados" as an explicit category rather than silently excluding
- Filter analytics by `parse_status = 'success'` only, with a clear label

**Detection:** Compare `len(df)` vs `df['ecog'].notna().sum()` for every clinical field used in aggregation.

**Phase:** Phase 2 (analytics). Must be designed into every chart from the start.

---

### Pitfall 9: Selectbox Patient Picker Does Not Scale

**What goes wrong:** The current patient detail view uses `st.selectbox` with all 851 patient names. As the list grows, scrolling through a dropdown of 1,000+ names becomes impractical. Names are not unique (common names in Brazil). Performance degrades as Streamlit serializes the full list on every rerun.

**Why it happens:** `st.selectbox` works well for <100 items. For large lists, it lacks search-as-you-type (built-in search is limited) and cannot show disambiguating info (prontuario, CID) in the dropdown.

**Prevention:**
- Replace `st.selectbox` with `st.text_input` for name search + filtered results table
- Show search results with disambiguating columns: nome, prontuario, CID, data consulta
- Click-to-select from the filtered table (use `st.dataframe` with `on_select` callback in newer Streamlit versions)
- Add search by prontuario number as alternative to name search

**Detection:** If loading the patient detail section takes >500ms or the dropdown lags, the selectbox is the bottleneck.

**Phase:** Phase 2 (patient detail navigation).

## Minor Pitfalls

### Pitfall 10: Excel Export Blows Up with Clinical Data

**What goes wrong:** The current export creates CSV/Excel from the patient table only. Adding 30+ clinical columns with JSON fields and long text (evolution, history) creates Excel files with cells exceeding the 32,767 character limit. openpyxl silently truncates.

**Prevention:**
- Truncate long text fields in exports (max 1000 chars with "..." indicator)
- Export JSON fields as separate sheets or flatten to individual columns
- Add export format options: "resumido" (key fields only) vs "completo" (all fields)
- Test export with the largest patient record before shipping

**Phase:** Phase 3 (export enhancement).

---

### Pitfall 11: No Date Parsing Consistency

**What goes wrong:** `data_consulta` is stored as String, not Date. Values may be "15/03/2025", "2025-03-15", "15-Mar-2025", or "15/03/25". Sorting by date, building timelines, or filtering by date range all fail or produce wrong order.

**Prevention:**
- Parse all date strings to ISO format (`YYYY-MM-DD`) at ingestion time or in a normalization layer
- Use `pd.to_datetime(df['data_consulta'], dayfirst=True, errors='coerce')` for Brazilian date format
- Store parsed dates as proper Date columns in future schema migrations
- For timeline views, skip records where date parsing fails rather than showing them at wrong positions

**Phase:** Phase 1 (data normalization).

---

### Pitfall 12: Streamlit Multipage App State Loss

**What goes wrong:** If the dashboard grows to multiple pages (overview, patient detail, analytics, export), Streamlit's multipage app model resets widget state when navigating between pages. A clinician filters by CID on the analytics page, switches to patient detail, and returns to find filters reset.

**Prevention:**
- Use `st.session_state` to persist filter values across page navigation
- Store active filters in session state with meaningful keys: `st.session_state['filter_cid']`
- Consider keeping the dashboard as a single page with `st.tabs()` instead of multipage (simpler state management for a single-user tool)
- If using multipage, initialize session state in a shared `utils.py` loaded by all pages

**Phase:** Phase 2 (dashboard structure decision).

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Data layer / schema | Duplicates in clinical_data (Pitfall 2) | Add unique constraint + dedup migration BEFORE any visualization |
| Data layer / schema | Date format inconsistency (Pitfall 11) | Normalize dates in a migration or query layer |
| Data normalization | CID/staging raw values (Pitfall 7) | Build normalization functions before building filters |
| Clinical detail view | Information overload (Pitfall 5) | Design with tabs and hierarchy, not flat dump |
| Clinical detail view | JSON as raw strings (Pitfall 6) | Build display formatters for JSON fields |
| Analytics/charts | Partial data bias (Pitfall 8) | Show N and completeness on EVERY metric |
| Analytics/charts | CID inference errors (Pitfall 3) | Add confidence indicators before showing CID charts |
| Patient navigation | Selectbox does not scale (Pitfall 9) | Use text search + filtered table |
| Caching | Stale data after extraction (Pitfall 1) | Fix caching strategy in Phase 1 |
| Export | Excel character limits (Pitfall 10) | Truncate and test with real data |
| Multi-page navigation | State loss (Pitfall 12) | Use session_state or single-page tabs |

## Sources

- [Streamlit Caching Docs](https://docs.streamlit.io/develop/concepts/architecture/caching) -- cache_data vs cache_resource behavior, TTL, mutation risks
- [Streamlit FAQ: Large Data Performance](https://discuss.streamlit.io/t/faq-how-to-improve-performance-of-apps-with-large-data/64007) -- chunking, pagination, format optimization
- [ICD Coding Reliability in Observational Studies (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC11528819/) -- coding variability across time and location
- [ICD Coding Quality in Radiation Oncology (PubMed)](https://pubmed.ncbi.nlm.nih.gov/25413428/) -- 70% baseline physician coding accuracy, metastatic case errors
- [Healthcare Dashboard UX Best Practices (Sidekick Interactive)](https://www.sidekickinteractive.com/designing-your-app/uxui-best-practices-for-healthcare-analytics-dashboards/) -- three-second rule, visual hierarchy
- [JMIR Scoping Review: Clinical Dashboards](https://medinform.jmir.org/2022/2/e32695) -- end-user contextual needs, reflection support
- Project CONCERNS.md -- duplicate clinical records, N+1 session creation, regex fragility
