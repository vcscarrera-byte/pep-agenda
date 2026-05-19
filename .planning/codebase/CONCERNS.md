# Codebase Concerns

**Analysis Date:** 2026-03-30

## Tech Debt

### Browser Popup Accumulation Risk
- **Issue:** Popup pages are only closed after PDF download attempt, and multiple strategies may spawn new tabs. No global cleanup on errors.
- **Files:** `scraper/patient_extractor.py` (lines 420-507), method `_download_last_consultation_pdf()`
- **Impact:** Long extractions (100+ patients) risk browser memory leak from unclosed popup tabs, especially if PDF downloads consistently fail.
- **Fix approach:**
  - Add pre-extraction check: `_close_extra_pages()` before navigating to each patient
  - Wrap all popup creation in try/finally to guarantee cleanup
  - Add global tab count monitoring to warn if > N tabs open

### Fragile Modal Detection
- **Issue:** Modal dismissal relies on rigid selectors that may not catch all modal types. Multiple fallback strategies suggest brittle detection.
- **Files:** `scraper/patient_extractor.py` (lines 111-188), method `_dismiss_overlays()`
- **Impact:** Modal failures cascade silently into downstream extraction steps, causing partial failures that are hard to diagnose.
- **Fix approach:**
  - Consolidate modal selectors into a single `config/modals.py` with test patterns
  - Add explicit waits with screenshot capture on modal failure
  - Log all dismissed modal types for debugging

### Insufficient Retry Logic
- **Issue:** Network failures and timeouts are caught broadly with `pass` statements, returning silent failures without retry.
- **Files:**
  - `scraper/patient_extractor.py` (lines 150-159, 272-273, 445-446, 462-491)
  - `scraper/interceptor.py` (lines 66-72)
- **Impact:** Transient network issues cause data loss that looks like extraction success when it's actually partial.
- **Fix approach:**
  - Implement exponential backoff for API calls (e.g., 3 retries with 1s, 2s, 5s delays)
  - Distinguish between "not found" (no retry) and "timeout" (retry worthy) errors
  - Add circuit breaker pattern if failure rate exceeds threshold

### Multiple PDF Download Strategies Without Priority
- **Issue:** Three different download strategies (API request, popup.pdf(), fetch+base64) are attempted serially without clear failure diagnostics.
- **Files:** `scraper/patient_extractor.py` (lines 407-515)
- **Impact:** Unclear which strategy fails most often; hard to optimize or detect systemic issues.
- **Fix approach:**
  - Add per-strategy logging (console + extraction_notes)
  - Track strategy success rate metrics in database
  - Add config option to prioritize fastest strategy per environment

## Known Bugs

### "Motivo do Acesso" Modal Incomplete Handling
- **Symptoms:** Non-primary doctor patient access may fail silently if the modal selection or save fails. Extraction continues as if successful.
- **Files:** `scraper/patient_extractor.py` (lines 111-160)
- **Trigger:** Access patient where user is not primary physician (logged warning in memory notes).
- **Workaround:** Retry extraction with `--force` flag; modal attempt will re-run.

### JWT Token Capture Unreliable
- **Symptoms:** JWT token may not be captured during login, falling back to intercepted API data which may be stale or incomplete.
- **Files:** `scraper/orchestrator.py` (lines 46-65)
- **Trigger:** Slow login page or page refresh during auth flow.
- **Workaround:** Manual login (headless=false) allows inspection; check browser logs.

### Hardcoded "Vinicius Carrera" Search in PDF Extraction
- **Symptoms:** If consultation is by different doctor, fallback uses first row (which may not be your consultation).
- **Files:** `scraper/patient_extractor.py` (lines 335-358)
- **Trigger:** Patient has multiple consultations, last one is not by Vinicius Carrera.
- **Workaround:** PDF will be downloaded but may be wrong doctor's report; add doctor name filter to config.

### Database Partial Uniqueness Issue
- **Symptoms:** `PatientDB.paciente_id` is unique, but `ClinicalDataDB` only has index (not unique constraint). Multiple parses of same PDF create duplicates.
- **Files:** `core/database.py` (lines 40-41)
- **Impact:** Dashboard may show duplicate clinical records; queries count higher than actual patients.
- **Fix approach:** Add unique constraint to `(paciente_id, data_consulta)` pair in `ClinicalDataDB`.

## Security Considerations

### Credentials Stored in Browser Profile
- **Risk:** Persistent browser context stores login session in `data/browser_profile/`. If compromised, attacker gains full system access.
- **Files:** `scraper/browser.py` (lines 18-19), `config/settings.py` (line 22)
- **Current mitigation:** `.env` credentials not committed; browser profile in .gitignore.
- **Recommendations:**
  - Add encryption for browser profile (Playwright doesn't support this natively)
  - Consider ephemeral browser mode (slower, but more secure)
  - Document that `data/` directory must be .gitignore'd and excluded from backups

### JWT Token Stored in Memory (List)
- **Risk:** `jwt_token = [None]` held in process memory across multiple function calls; could be exposed in dumps.
- **Files:** `scraper/orchestrator.py` (lines 46, 88)
- **Current mitigation:** Token not logged; only used for API requests.
- **Recommendations:**
  - Use `SecretStr` from pydantic_settings
  - Clear token after use: `jwt_token[0] = None` after orchestrator completes

### PDF Downloads Stored Unencrypted
- **Risk:** Patient PDFs (with PHI) stored in plain `data/pdfs/` directory.
- **Files:** `scraper/patient_extractor.py` (lines 400-510)
- **Current mitigation:** Directory should be gitignored and excluded from syncs.
- **Recommendations:**
  - Add filesystem encryption awareness to setup docs
  - Consider adding file-level encryption for sensitive PDFs
  - Log PDF access attempts

## Performance Bottlenecks

### N+1 Session Creation in Repository
- **Problem:** Every repository method creates new session via `self._session_factory()`. With 100+ patients, this creates 200+ database connections.
- **Files:** `core/repository.py` (lines 15-127)
- **Cause:** Each `with self._session_factory()` is a new SQLAlchemy session. No connection pooling across calls.
- **Improvement path:**
  - Batch operations: Load all patients once, filter in-memory
  - Cache frequently accessed counts (total, success, error)
  - Use async SQLAlchemy for concurrent patient extraction

### Sleep-Based Synchronization
- **Problem:** `time.sleep()` used for both rate limiting and waiting for UI. Page may load before sleep completes (wasted time) or after (race condition).
- **Files:** Multiple:
  - `scraper/orchestrator.py` (line 147)
  - `scraper/patient_extractor.py` (lines 199-203, 314-326)
  - `scraper/agenda_crawler.py` (lines 129-137)
- **Cause:** Playwright has `wait_for_load_state()` and `wait_for_selector()`, but code adds hard sleeps anyway.
- **Improvement path:**
  - Replace fixed sleeps with proper Playwright waits where possible
  - Use `max()` to enforce minimum delay without extra waits: `time.sleep(max(request_delay - elapsed, 0))`

### PDF Text Extraction via Tempfile
- **Problem:** `extract_pdf_text()` creates temporary file, writes full PDF, then deletes. For large PDFs (e.g., 50+ page reports), this is slow.
- **Files:** `core/pdf_parser.py` (lines 81-116)
- **Cause:** pdfplumber requires file path, doesn't support in-memory extraction.
- **Improvement path:**
  - Consider streaming extraction if pdfplumber adds support
  - Batch PDF parsing (parse multiple PDFs in parallel with multiprocessing)

### Regex-Based PDF Parsing is Fragile
- **Problem:** 100+ hardcoded regex patterns for CID detection; each patient PDF parse requires trying all patterns.
- **Files:** `core/pdf_parser.py` (lines 160-200, 193-200, 329-337)
- **Cause:** No structure to PDF text; layout varies by template.
- **Improvement path:**
  - Build regex index (precompile patterns once at startup)
  - For high-volume extraction, consider LLM-based parsing (Claude API via `claude_pdf_tool`)

## Fragile Areas

### Agenda Crawler Date Navigation
- **Files:** `scraper/agenda_crawler.py` (lines 153-185)
- **Why fragile:**
  - Relies on exact selector for date input: `input[placeholder="dd/mm/aaaa"]`
  - Triple-click + fill pattern assumes specific input behavior
  - If PEP changes date input (e.g., date picker widget), crawler breaks
  - No validation that selected date matches what API returns
- **Safe modification:**
  - Add selector to `config/selectors.py` for easy updates
  - Validate that fetched data matches requested date
  - Add screenshot capture on date input failure
- **Test coverage:** Minimal (no unit tests for crawler)

### Patient Extractor Email Extraction Strategy
- **Files:** `scraper/patient_extractor.py` (lines 242-290)
- **Why fragile:**
  - Tries 3 different sources (API call, intercepted API, fallback)
  - Field names vary: `ds_email`, `email`, `e_mail` (case-insensitive)
  - API call may fail silently (caught as `Exception`)
  - Partial success (email found but not phone) doesn't update notes
- **Safe modification:**
  - Test each API response structure independently
  - Add explicit logging per strategy (not just console)
  - Validate email format after extraction
- **Test coverage:** None (extraction is end-to-end only)

### PDF Download via Popup Tabs
- **Files:** `scraper/patient_extractor.py` (lines 407-515)
- **Why fragile:**
  - Relies on PEP opening PDF in new tab on second click (undocumented behavior)
  - Expects popup URL to match pattern: `/relatorio/consulta/{uuid}/{atendimento_id}`
  - Three fallback strategies suggest frequent breakage
  - No assertion that downloaded bytes are actually PDF
- **Safe modification:**
  - Add PDF header validation: `assert data[:4] == b'%PDF'`
  - Add screenshot capture if popup fails
  - Log popup URL for debugging
- **Test coverage:** None

### Modal Dismissal with Keyboard Escape
- **Files:** `scraper/patient_extractor.py` (lines 181-188)
- **Why fragile:**
  - Keyboard escape works for some modals, not others (depends on modal library)
  - If modal captures keyboard, escape may not propagate
  - No feedback whether escape actually closed modal
- **Safe modification:**
  - After pressing escape, verify modal is gone: `assert not modal.is_visible(timeout=2000)`
  - Add visual confirmation (screenshot) before continuing
- **Test coverage:** None

## Scaling Limits

### Browser Context Memory Usage
- **Current capacity:** Single persistent browser context
- **Limit:** ~1 patient per 5-10 seconds (with 1.5s rate limit + navigation + extraction). For 100 patients: ~10 minutes.
- **Memory impact:** Playwright chromium uses 200-400MB + caches. Long runs may exceed available RAM.
- **Scaling path:**
  - Monitor memory during extraction; pause if > 80% usage
  - Consider worker pool (multiple browser instances on separate processes)
  - Implement checkpointing (save progress every 20 patients) to allow restart

### Database File Size
- **Current capacity:** SQLite (single file) suitable for <10k patients
- **Limit:** SQLite becomes slow at >100k rows, locking on concurrent writes
- **Scaling path:**
  - For >10k patients, migrate to PostgreSQL
  - Add indexing on `(paciente_id, extraction_status)`
  - Implement archival strategy (move old runs to separate table)

### PDF Directory Disk Space
- **Current capacity:** Assuming 100KB per PDF, 1000 patients = 100MB
- **Limit:** 100k patients = 10GB (may exceed typical backup/sync capacity)
- **Scaling path:**
  - Store PDFs externally (S3, Azure Blob)
  - Implement PDF archival (compress old PDFs to .tar.gz)
  - Add cleanup policy (delete PDFs >1 year old)

## Dependencies at Risk

### Playwright Version Pinning
- **Risk:** `playwright>=1.40` is loose. Future 1.50+ may change Sync API.
- **Impact:** If Playwright makes breaking changes, extraction may fail without explicit update.
- **Migration plan:**
  - Pin to specific version: `playwright==1.48.2` (or latest tested)
  - Add CI test on new Playwright releases before updating

### Streamlit Caching Issue
- **Risk:** `@st.cache_resource` may not clear on code changes; old repo may be used.
- **Impact:** Dashboard shows stale data after extraction.
- **Migration plan:**
  - Add manual cache clear button on dashboard
  - Use session-based caching instead of global

### pdfplumber Text Extraction Limits
- **Risk:** Some PDFs may be corrupted or use unusual encodings; pdfplumber may fail silently.
- **Impact:** Clinical data extracted as empty or garbage (marked as "error").
- **Migration plan:**
  - Add validation: if extracted text is <100 chars, treat as corrupt
  - Consider fallback to OCR for image-only PDFs (not implemented)

## Missing Critical Features

### No Data Validation Layer
- **Problem:** Patient data (phone, email) accepted as-is without validation. Email regex not enforced in extraction.
- **Blocks:** Cannot reliably filter valid contacts; export contains invalid phone numbers.
- **Fix approach:**
  - Add `ValidatedPatient` model with email/phone regex validation
  - Mark invalid contacts in `extraction_notes`
  - Add validation report to dashboard

### No Extraction Resume on Browser Crash
- **Problem:** If Playwright crashes mid-extraction, all progress is lost (database has partial data, but extraction run appears incomplete).
- **Blocks:** Cannot recover from browser crashes without full re-extraction.
- **Fix approach:**
  - Save checkpoint after every 10 patients
  - On restart, check last successful `paciente_id` and resume from next
  - Track start/end time per patient for debugging

### No PDF Parsing Quality Metrics
- **Problem:** Clinical data extraction success (61%) but no insight into which fields fail most often.
- **Blocks:** Cannot prioritize improvements; hard to justify LLM-based parsing.
- **Fix approach:**
  - Track per-field extraction success rate: CID (85%), ECOG (40%), etc.
  - Add detailed parse report to dashboard
  - Flag most common parse failures (e.g., "ECOG not found in 60% of PDFs")

### No Rate Limiting Adaptive Adjustment
- **Problem:** Fixed 1.5s delay works for good connections but is wasted on slow networks.
- **Blocks:** Cannot optimize extraction speed per environment.
- **Fix approach:**
  - Measure actual response times
  - Increase delay if timeout rate > 5%
  - Log adaptive delay changes

## Test Coverage Gaps

### No Unit Tests for Web Scraping Components
- **What's not tested:** Selector validity, modal detection, date navigation
- **Files:** `scraper/` directory entirely untested
- **Risk:** Changes to selectors break extraction without warning; modal changes go undetected.
- **Priority:** High - selector drift is the #1 cause of extraction failures

### No Integration Tests for PDF Parsing
- **What's not tested:** PDF text extraction quality, regex pattern accuracy, CID inference
- **Files:** `core/pdf_parser.py` untested
- **Risk:** PDF format changes cause silent extraction failures (marked as "partial" without explanation).
- **Priority:** High - PDF parsing is the most fragile component

### No End-to-End Test with Mock Data
- **What's not tested:** Full orchestration pipeline (auth → crawl → extract → parse)
- **Files:** No test/ directory
- **Risk:** New feature breaks entire pipeline; caught only in production.
- **Priority:** Medium - difficult to test without real PEP credentials

### No Test for Concurrent Browser Operations
- **What's not tested:** Multiple popup handling, session persistence, modal dismissal under load
- **Files:** `scraper/patient_extractor.py` popup logic
- **Risk:** Race conditions (e.g., modal appears during popup close) cause intermittent failures.
- **Priority:** Medium - rare but hard to debug

---

*Concerns audit: 2026-03-30*
