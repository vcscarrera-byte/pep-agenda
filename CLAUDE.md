<!-- GSD:project-start source:PROJECT.md -->
## Project

**PEP Pacientes — Dashboard Clínico**

Ferramenta para oncologistas que extrai dados de pacientes do PEP Oncologia D'Or (Tasy) via web scraping, parseia PDFs de consulta, e apresenta tudo em um dashboard Streamlit. Atualmente o scraper e parser estão funcionais (901 pacientes, 851 PDFs extraídos), mas o dashboard só mostra dados cadastrais básicos — os dados clínicos ricos extraídos dos PDFs ainda não aparecem.

**Core Value:** O oncologista deve conseguir visualizar, buscar e analisar os dados clínicos dos seus pacientes (CID, estadiamento, Gleason, ECOG, medicamentos, exames) de forma rápida e completa, diretamente no dashboard.

### Constraints

- **Stack**: Streamlit — manter o framework atual, não migrar para outro
- **Data**: Read-only — dashboard não modifica dados, apenas visualiza
- **Ambiente**: macOS local com conda — sem necessidade de containerização
- **Compatibilidade**: Manter estrutura existente (config/, core/, dashboard/, scraper/) intacta
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.x - Full project (scraper, PDF parser, dashboard, CLI)
## Runtime
- Python 3.x (standard CPython)
- pip
- Lockfile: `requirements.txt` (present)
## Frameworks
- Streamlit 1.30+ - Web dashboard (`dashboard/app.py`)
- Typer - CLI framework for command-line interface (`scripts/run_extraction.py`)
- Playwright 1.40+ - Headless browser control for web scraping (`scraper/browser.py`)
- SQLAlchemy 2.0+ - ORM for database abstraction (`core/database.py`)
- SQLite3 - Local database (via SQLAlchemy)
- Pydantic 2.0+ - Data validation and settings management (`config/settings.py`, `core/models.py`)
- Pydantic Settings 2.0+ - Environment-based configuration
- pdfplumber - PDF text extraction and parsing (`core/pdf_parser.py`)
- pandas 2.0+ - DataFrames for data manipulation (`dashboard/app.py`)
- openpyxl - Excel export (`dashboard/app.py`)
- rich - Terminal output formatting and progress bars (console, tables, logging)
- python-dateutil - Date parsing and manipulation
## Key Dependencies
- `playwright>=1.40` - Browser automation for PEP Oncologia D'Or scraping
- `pydantic>=2.0` + `pydantic-settings>=2.0` - Configuration and data validation
- `sqlalchemy>=2.0` - ORM for persistent data storage
- `pdfplumber` - PDF text extraction from clinical documents
- `streamlit>=1.30` - Dashboard web interface
- `rich` - CLI formatting, progress indicators, console output
- `typer` - CLI command framework
- `python-dotenv` - Environment variable loading
## Configuration
- `.env` file (present, not committed)
- `.env.example` file with all required variables
- Pydantic Settings class in `config/settings.py` - validates at startup
- No build system required (pure Python)
- `scripts/run_dashboard.py` - Entry point for Streamlit dashboard
- `scripts/run_extraction.py` - Entry point for CLI extraction
## Platform Requirements
- Python 3.8+
- Chromium/Chrome browser (Playwright manages this)
- ~500MB disk space for browser profile and PDFs
- Python 3.8+
- Chromium/Chrome binary (Playwright installs via `playwright install`)
- Local filesystem for SQLite database and PDF storage
- Environment variables configured (no secrets in code)
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Module files use lowercase with underscores: `patient_extractor.py`, `agenda_crawler.py`, `pdf_parser.py`
- Packages use lowercase: `scraper/`, `core/`, `config/`, `dashboard/`
- Test files would follow pattern: `test_*.py` or `*_test.py` (none currently exist)
- Snake_case for all function definitions: `extract_pdf_text()`, `_get_field()`, `_navigate_to_patient()`
- Private/internal functions prefixed with single underscore: `_clean_section()`, `_extract_between()`, `_handle_motivo_acesso()`
- Public methods follow snake_case: `extract()`, `upsert_patient()`, `ensure_logged_in()`
- Snake_case for all variables: `paciente_id`, `telefone_celular`, `extraction_status`, `browser_data_dir`
- Portuguese domain terms used when appropriate: `pdf_dir`, `data_consulta_pdf`, `prontuario`
- Constant-like settings use UPPER_CASE with uppercase first: `base_url`, `api_url` in Settings class
- PascalCase for all class names: `Patient`, `ExtractionStatus`, `PatientRepository`, `TasyAuth`, `PatientExtractor`
- Enum members in UPPER_CASE: `PENDING`, `SUCCESS`, `PARTIAL`, `ERROR`
- Database ORM classes suffixed with `DB`: `PatientDB`, `ClinicalDataDB`, `ExtractionRunDB`
- Data classes with descriptive names: `ClinicalData`, `AgendaPatient`, `ExtractionRun`
## Code Style
- No explicit formatter detected (no .prettierrc or similar)
- 4-space indentation (standard Python)
- Max line length appears to be ~100 characters (no enforced limit detected)
- Imports organized with blank lines between groups
- No linting configuration found (.eslintrc, pylintrc, etc.)
- No type checking enforced (uses Optional, Union but no mypy config)
## Import Organization
- No aliases detected (no `from . import` patterns or `@` prefixes)
- Absolute imports used throughout: `from config.settings import ...`, `from core.repository import ...`
- No `__all__` defined in any module
- Barrel files not used (each import is explicit)
## Error Handling
- Try/except blocks used for browser operations and network failures: `try: self.page.goto(...) except Exception as e:`
- Generic `Exception` catching common; error context provided via `console.print()` with rich formatting
- No custom exception classes defined
- Fallback logic for auth failures: attempts auto-login, falls back to manual login
- Silent exception handling in destructive operations: `try: except Exception: pass` for modal dismissal
## Logging
- Initialize console at module level: `console = Console()` in each scraper/core module
- Color-coded output: `[green]`, `[yellow]`, `[red]`, `[cyan]`, `[dim]`, `[bold]`
- Messages include context and status: `console.print(f"[cyan]Extraindo... {nome}[/cyan]")`
- Progress tracking with rich.progress: `Progress`, `BarColumn`, `TextColumn`, `TimeRemainingColumn`
- No traditional logging framework (no logging.py imports)
- `scraper/auth.py`: Login status and session checks
- `scraper/orchestrator.py`: Extraction pipeline summary with `===` borders
- `scraper/patient_extractor.py`: Per-patient extraction status
- `core/pdf_parser.py`: PDF parsing issues via `console.print()`
## Comments
- Module docstrings for complex components: `"""Parser híbrido de PDFs de consulta PEP Oncologia D'Or..."`
- Class docstrings for public classes: `"""Handles automated login with credentials from .env."""`
- Complex logic sections commented: `# Step 1: Navigate to patient page`, `# Pre-populate from agenda data`
- Section separators with comment lines: `# ------------------------------------------------------------------`
- Not applicable (Python project)
- Pydantic model docstrings used: `class Patient(BaseModel): """Patient record extracted from PEP...."""`
- Dataclass field descriptions via comments above fields
## Function Design
- Methods typically 30-60 lines
- Extraction orchestrator is larger (150+ lines) but highly structured with clear phases
- Helper functions kept small: `_get_field()` ~10 lines, `_clean_section()` ~15 lines
- Explicit parameter types where possible: `def __init__(self, page: Page, settings: Settings):`
- Optional parameters with defaults: `jwt_token: str | None = None`, `limit: int = 0`
- Related parameters grouped: `start_date: date | None = None, end_date: date | None = None`
- Settings/configuration injected via constructor: `self.settings = settings or Settings()`
- Explicit return types used: `-> Patient`, `-> bool`, `-> None`, `-> Optional[ExtractionRun]`
- Multiple returns via tuple: `return ExtractionRun(...), success_count` (not observed but pattern used with tuples)
- None for void operations: `def update_run(self, run: ExtractionRun) -> None:`
## Module Design
- All public classes and functions are implicitly public (no `_` prefix)
- Entry points are scripts: `scripts/run_extraction.py`, `scripts/run_dashboard.py`
- No `__init__.py` exports defined (mostly empty init files)
- Dashboard uses relative imports: `sys.path.insert(0, str(Path(__file__).resolve().parent.parent))`
- Core modules explicit about dependencies: `from core.database import get_session_factory`
## Type Annotations
- Optional types: `Optional[str]`, `str | None` (mixed Python 3.9 and 3.10+ syntax)
- Union types for status: `ExtractionStatus` enum for type safety
- Pydantic models for data validation: `Patient(BaseModel)`, `ClinicalData(BaseModel)`
- SQLAlchemy ORM types: `Column(String)`, `Column(Integer)`, `Column(DateTime)`
## Enums and Constants
- `ExtractionStatus` enum in `core/models.py`: PENDING, SUCCESS, PARTIAL, ERROR
- Settings stored in Pydantic BaseSettings class: `config/settings.py`
- HTML/CSS selectors stored in configuration: `config/selectors.py` (not examined but referenced)
- Date input selector as class constant: `DATE_INPUT_SELECTOR = 'input[placeholder="dd/mm/aaaa"]'`
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- **Pipeline-driven**: Multi-stage orchestrated workflow (auth → crawl → extract → parse → store)
- **Browser automation**: Playwright-based web scraper with session persistence
- **API interception**: Captures structured REST responses alongside DOM scraping
- **SQLAlchemy ORM**: Standardized database access with Pydantic models
- **CLI-first operations**: Typer-based command interface for extraction and analysis
- **Dashboard visualization**: Streamlit app for patient data inspection and metrics
## Layers
- Purpose: Web automation and data extraction from PEP Oncologia D'Or platform
- Location: `scraper/`
- Contains: Browser control, authentication, agenda crawling, patient detail extraction, HTTP interception
- Depends on: Playwright, RestInterceptor, Settings, Core models
- Used by: ExtractionOrchestrator
- Purpose: Data models, persistence, and business logic
- Location: `core/`
- Contains: SQLAlchemy models, ORM session factory, Pydantic domain models, PDF parsing
- Depends on: SQLAlchemy, Pydantic, pdfplumber
- Used by: Repository layer, PDF processing
- Purpose: Data access abstraction and query coordination
- Location: `core/repository.py`
- Contains: PatientRepository with CRUD operations, run tracking, clinical data persistence
- Depends on: Core models, Database layer
- Used by: Orchestrator, Dashboard, CLI
- Purpose: Centralized settings and UI selectors
- Location: `config/`
- Contains: Environment-driven settings (Pydantic), CSS selector registry for Tasy UI
- Depends on: Pydantic settings, python-dotenv
- Used by: All other layers
- Purpose: Visualization and exploration of extracted patient data
- Location: `dashboard/`
- Contains: Streamlit application with metrics, filtering, detail views
- Depends on: Repository, Pandas, Streamlit
- Used by: End user for analysis
- Purpose: Command-line interface for extraction, analysis, and PDF parsing
- Location: `scripts/run_extraction.py`
- Contains: Extract command (run full pipeline), status command (show metrics), parse_pdfs command (PDF processing)
- Depends on: Orchestrator, Repository, Typer
- Used by: User operations
## Data Flow
- **Session**: Playwright context with persistent browser profile (`data/browser_profile/`)
- **Patient State**: SQLite `patients` table tracks extraction status and metadata
- **Run State**: `extraction_runs` table records session-level metrics
- **Clinical State**: `clinical_data` table stores parsed PDF data
- **API Responses**: RestInterceptor keeps in-memory cache of last responses per URL pattern
## Key Abstractions
- Purpose: Coordinates full extraction pipeline workflow
- Examples: `scraper/orchestrator.py:ExtractionOrchestrator`
- Pattern: Conductor pattern - manages browser, auth, interceptor, crawler, extractor; handles resumability and session checks
- Purpose: Non-blocking capture of REST API responses without DOM parsing
- Examples: `scraper/interceptor.py:RestInterceptor`
- Pattern: Event listener + in-memory cache; allows async API response capture while browser continues navigation
- Purpose: Encapsulates login flow (automatic + manual fallback)
- Examples: `scraper/auth.py:TasyAuth`
- Pattern: State machine - detects logged-in state, routes to auto-login or manual wait
- Purpose: Multi-strategy extraction from patient detail page (DOM + API + download)
- Examples: `scraper/patient_extractor.py:PatientExtractor`
- Pattern: Strategy pattern - 3 email extraction strategies, fallback-first approach
- Purpose: Unified data access - upsert, query, aggregation
- Examples: `core/repository.py:PatientRepository`
- Pattern: Repository pattern with Pydantic ↔ SQLAlchemy conversion
- Purpose: Lifecycle management of Playwright context (launch/close)
- Examples: `scraper/browser.py:TasyBrowser`
- Pattern: Context manager - __enter__/__exit__ for clean resource handling
## Entry Points
- Location: `scripts/run_extraction.py`
- Triggers: `python scripts/run_extraction.py extract [--force] [--limit N] [--start-date] [--end-date]`
- Responsibilities: Parse CLI args, instantiate ExtractionOrchestrator, run full pipeline
- Location: `scripts/run_extraction.py:status()`
- Triggers: `python scripts/run_extraction.py status`
- Responsibilities: Query repository, display metrics and field completeness
- Location: `scripts/run_extraction.py:parse_pdfs()`
- Triggers: `python scripts/run_extraction.py parse_pdfs [--limit N]`
- Responsibilities: Iterate PDF files, parse each, store clinical data
- Location: `dashboard/app.py`
- Triggers: `streamlit run dashboard/app.py`
- Responsibilities: Load patient data from repository, render metrics/table/filters, show patient details
## Error Handling
- **Extraction Failures**: Caught at orchestrator loop level; patient marked PARTIAL or ERROR, extraction continues
- **Session Expiry**: Checked every 20 patients; triggered re-login before next patient
- **Missing Data**: Extraction status reflects completeness: SUCCESS (phone + email + PDF), PARTIAL (some fields), ERROR (critical fields missing)
- **PDF Parsing**: Failures logged to parse_notes; parse_status set to "error", loop continues
- **Navigation Timeouts**: 60s default; catches and retries with extended wait time
## Cross-Cutting Concerns
- Rich Console for colorized CLI output (status messages, errors, warnings)
- No persistent logs; console-based progress indicators during extraction
- PDF parsing errors printed inline during batch processing
- Pydantic models enforce field types and optional constraints (Patient, ExtractionRun, ClinicalData)
- Database models match domain models (PatientDB, ExtractionRunDB, ClinicalDataDB)
- Email extraction includes regex validation for format
- Credentials from .env: username, password, password2 (PIN)
- Session persisted in browser profile directory
- JWT captured during login for optional API fallback
- Manual login fallback if auto-login fails or credentials missing
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
