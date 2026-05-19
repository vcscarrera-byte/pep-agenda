# Architecture

**Analysis Date:** 2026-03-30

## Pattern Overview

**Overall:** Layered ETL + Dashboard architecture with clear separation between extraction pipeline, data persistence, and presentation.

**Key Characteristics:**
- **Pipeline-driven**: Multi-stage orchestrated workflow (auth → crawl → extract → parse → store)
- **Browser automation**: Playwright-based web scraper with session persistence
- **API interception**: Captures structured REST responses alongside DOM scraping
- **SQLAlchemy ORM**: Standardized database access with Pydantic models
- **CLI-first operations**: Typer-based command interface for extraction and analysis
- **Dashboard visualization**: Streamlit app for patient data inspection and metrics

## Layers

**Scraper Layer:**
- Purpose: Web automation and data extraction from PEP Oncologia D'Or platform
- Location: `scraper/`
- Contains: Browser control, authentication, agenda crawling, patient detail extraction, HTTP interception
- Depends on: Playwright, RestInterceptor, Settings, Core models
- Used by: ExtractionOrchestrator

**Core Layer:**
- Purpose: Data models, persistence, and business logic
- Location: `core/`
- Contains: SQLAlchemy models, ORM session factory, Pydantic domain models, PDF parsing
- Depends on: SQLAlchemy, Pydantic, pdfplumber
- Used by: Repository layer, PDF processing

**Repository Layer:**
- Purpose: Data access abstraction and query coordination
- Location: `core/repository.py`
- Contains: PatientRepository with CRUD operations, run tracking, clinical data persistence
- Depends on: Core models, Database layer
- Used by: Orchestrator, Dashboard, CLI

**Configuration Layer:**
- Purpose: Centralized settings and UI selectors
- Location: `config/`
- Contains: Environment-driven settings (Pydantic), CSS selector registry for Tasy UI
- Depends on: Pydantic settings, python-dotenv
- Used by: All other layers

**Dashboard Layer:**
- Purpose: Visualization and exploration of extracted patient data
- Location: `dashboard/`
- Contains: Streamlit application with metrics, filtering, detail views
- Depends on: Repository, Pandas, Streamlit
- Used by: End user for analysis

**CLI Layer:**
- Purpose: Command-line interface for extraction, analysis, and PDF parsing
- Location: `scripts/run_extraction.py`
- Contains: Extract command (run full pipeline), status command (show metrics), parse_pdfs command (PDF processing)
- Depends on: Orchestrator, Repository, Typer
- Used by: User operations

## Data Flow

**Full Extraction Pipeline:**

1. **Authentication Phase**
   - User runs `python scripts/run_extraction.py extract`
   - TasyAuth navigates to `/atendimento/agenda` page
   - Auto-login triggered if credentials in .env (username + password + optional PIN)
   - Session persists via browser_data_dir (browser profile)

2. **Agenda Discovery Phase**
   - AgendaCrawler starts on agenda page (already logged in)
   - RestInterceptor begins listening for API responses
   - Crawler iterates backward through date range (default: today to 2 years back)
   - For each day: fetches patient list from that day's agenda
   - Deduplicates by paciente_id, collects basic info (name, phone, data_consulta)
   - Returns: list[AgendaPatient]

3. **JWT Capture Phase**
   - During auth.ensure_logged_in(), page router captures Bearer token from API requests
   - JWT stored in memory for direct API calls to pep-api endpoint
   - Used by PatientExtractor for potential fallback API calls

4. **Detailed Extraction Phase**
   - ExtractionOrchestrator iterates through agenda patients
   - For each patient: PatientExtractor.extract(AgendaPatient) → Patient
   - Extraction steps:
     a. Navigate to patient detail page (`/atendimento/paciente/{paciente_id}`)
     b. Extract UUID from cabecalho API response
     c. Extract email via 3 strategies: modal dialog, API lookup, fallback to agenda
     d. Download PDF of last consultation (if available)
   - Check session health every 20 patients, re-login if expired
   - Rate limiting: configurable delay between patients (default 1.5s)

5. **Persistence Phase**
   - PatientRepository.upsert_patient() stores to SQLite
   - ExtractionRun metadata tracked (started_at, finished_at, success/error counts)
   - Extraction status: SUCCESS (all fields), PARTIAL (some fields), ERROR (missing core data)

6. **PDF Parsing Phase** (optional, separate command)
   - User runs `python scripts/run_extraction.py parse_pdfs`
   - parse_pdf() extracts text from PDF (handles PKCS#7 signed PDFs)
   - Hybrid extraction: regex patterns for fixed fields + LLM (Claude API) for free text
   - ClinicalData persisted to clinical_data table
   - Parse status: success, partial, or error

**State Management:**
- **Session**: Playwright context with persistent browser profile (`data/browser_profile/`)
- **Patient State**: SQLite `patients` table tracks extraction status and metadata
- **Run State**: `extraction_runs` table records session-level metrics
- **Clinical State**: `clinical_data` table stores parsed PDF data
- **API Responses**: RestInterceptor keeps in-memory cache of last responses per URL pattern

## Key Abstractions

**ExtractionOrchestrator:**
- Purpose: Coordinates full extraction pipeline workflow
- Examples: `scraper/orchestrator.py:ExtractionOrchestrator`
- Pattern: Conductor pattern - manages browser, auth, interceptor, crawler, extractor; handles resumability and session checks

**RestInterceptor:**
- Purpose: Non-blocking capture of REST API responses without DOM parsing
- Examples: `scraper/interceptor.py:RestInterceptor`
- Pattern: Event listener + in-memory cache; allows async API response capture while browser continues navigation

**TasyAuth:**
- Purpose: Encapsulates login flow (automatic + manual fallback)
- Examples: `scraper/auth.py:TasyAuth`
- Pattern: State machine - detects logged-in state, routes to auto-login or manual wait

**PatientExtractor:**
- Purpose: Multi-strategy extraction from patient detail page (DOM + API + download)
- Examples: `scraper/patient_extractor.py:PatientExtractor`
- Pattern: Strategy pattern - 3 email extraction strategies, fallback-first approach

**PatientRepository:**
- Purpose: Unified data access - upsert, query, aggregation
- Examples: `core/repository.py:PatientRepository`
- Pattern: Repository pattern with Pydantic ↔ SQLAlchemy conversion

**TasyBrowser:**
- Purpose: Lifecycle management of Playwright context (launch/close)
- Examples: `scraper/browser.py:TasyBrowser`
- Pattern: Context manager - __enter__/__exit__ for clean resource handling

## Entry Points

**Extraction (CLI):**
- Location: `scripts/run_extraction.py`
- Triggers: `python scripts/run_extraction.py extract [--force] [--limit N] [--start-date] [--end-date]`
- Responsibilities: Parse CLI args, instantiate ExtractionOrchestrator, run full pipeline

**Status Reporting (CLI):**
- Location: `scripts/run_extraction.py:status()`
- Triggers: `python scripts/run_extraction.py status`
- Responsibilities: Query repository, display metrics and field completeness

**PDF Parsing (CLI):**
- Location: `scripts/run_extraction.py:parse_pdfs()`
- Triggers: `python scripts/run_extraction.py parse_pdfs [--limit N]`
- Responsibilities: Iterate PDF files, parse each, store clinical data

**Dashboard:**
- Location: `dashboard/app.py`
- Triggers: `streamlit run dashboard/app.py`
- Responsibilities: Load patient data from repository, render metrics/table/filters, show patient details

## Error Handling

**Strategy:** Try-best approach with graceful degradation and status tracking

**Patterns:**

- **Extraction Failures**: Caught at orchestrator loop level; patient marked PARTIAL or ERROR, extraction continues
- **Session Expiry**: Checked every 20 patients; triggered re-login before next patient
- **Missing Data**: Extraction status reflects completeness: SUCCESS (phone + email + PDF), PARTIAL (some fields), ERROR (critical fields missing)
- **PDF Parsing**: Failures logged to parse_notes; parse_status set to "error", loop continues
- **Navigation Timeouts**: 60s default; catches and retries with extended wait time

## Cross-Cutting Concerns

**Logging:**
- Rich Console for colorized CLI output (status messages, errors, warnings)
- No persistent logs; console-based progress indicators during extraction
- PDF parsing errors printed inline during batch processing

**Validation:**
- Pydantic models enforce field types and optional constraints (Patient, ExtractionRun, ClinicalData)
- Database models match domain models (PatientDB, ExtractionRunDB, ClinicalDataDB)
- Email extraction includes regex validation for format

**Authentication:**
- Credentials from .env: username, password, password2 (PIN)
- Session persisted in browser profile directory
- JWT captured during login for optional API fallback
- Manual login fallback if auto-login fails or credentials missing

---

*Architecture analysis: 2026-03-30*
