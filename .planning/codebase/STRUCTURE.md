# Codebase Structure

**Analysis Date:** 2026-03-30

## Directory Layout

```
PEP_pacientes/
├── scraper/            # Web automation and data extraction
├── core/               # Domain models, database, business logic
├── config/             # Settings and UI selectors
├── dashboard/          # Streamlit visualization application
├── scripts/            # CLI entry points
├── data/               # Runtime data (browser profile, DB, PDFs)
├── .planning/          # GSD codebase documentation
├── .env                # Credentials (not committed)
├── .env.example        # Credential template
├── requirements.txt    # Python dependencies
└── .gitignore          # Git ignore rules
```

## Directory Purposes

**scraper/:**
- Purpose: Web automation, browser control, data extraction from PEP platform
- Contains: Browser lifecycle, authentication, REST interception, agenda crawling, patient extraction
- Key files: `orchestrator.py`, `browser.py`, `auth.py`, `agenda_crawler.py`, `patient_extractor.py`, `interceptor.py`

**core/:**
- Purpose: Data models, ORM, persistence, business logic
- Contains: Pydantic domain models, SQLAlchemy ORM models, database initialization, repository pattern, PDF parsing
- Key files: `models.py`, `database.py`, `repository.py`, `pdf_parser.py`

**config/:**
- Purpose: Centralized configuration and UI element locators
- Contains: Environment-driven settings, CSS selector registry for Tasy pages
- Key files: `settings.py`, `selectors.py`, `__init__.py`

**dashboard/:**
- Purpose: Streamlit web application for data visualization and exploration
- Contains: Main app page, Streamlit configuration, metrics, filtering, patient details
- Key files: `app.py`, `__init__.py`, `pages/` (subpages if added)

**scripts/:**
- Purpose: Command-line entry points for extraction, reporting, parsing
- Contains: Typer CLI app with extract, status, parse_pdfs commands
- Key files: `run_extraction.py`, `run_dashboard.py`

**data/:**
- Purpose: Runtime data storage (generated, not committed)
- Contains: SQLite database, PDFs, browser profile with cookies/cache
- Key files: `pep_pacientes.db`, `pdfs/`, `browser_profile/`

**.planning/:**
- Purpose: GSD codebase documentation
- Contains: ARCHITECTURE.md, STRUCTURE.md, CONVENTIONS.md, TESTING.md, CONCERNS.md
- Key files: (this directory)

## Key File Locations

**Entry Points:**
- `scripts/run_extraction.py`: Main CLI app (Typer) - extract, status, parse_pdfs commands
- `scripts/run_dashboard.py`: Streamlit dashboard launcher
- `dashboard/app.py`: Streamlit main page

**Configuration:**
- `config/settings.py`: Pydantic BaseSettings with environment variables (base_url, medico_id, db_path, etc.)
- `config/selectors.py`: CSS selector registry for Tasy page elements (agenda, patient page, modals)
- `.env`: Credentials (username, password, password2) - NOT committed

**Core Logic:**
- `scraper/orchestrator.py`: Pipeline conductor - coordinates browser, auth, crawl, extract, store
- `scraper/browser.py`: Playwright context manager (persistent profile)
- `scraper/auth.py`: Login automation (auto + manual fallback)
- `scraper/agenda_crawler.py`: Agenda crawling by date range (returns list of AgendaPatient)
- `scraper/patient_extractor.py`: Patient detail extraction (phone, email, PDF download)
- `scraper/interceptor.py`: REST API response interception and caching
- `core/models.py`: Pydantic domain models (Patient, ExtractionRun, ExtractionStatus enum)
- `core/database.py`: SQLAlchemy ORM models (PatientDB, ClinicalDataDB, ExtractionRunDB)
- `core/repository.py`: Data access layer (upsert, query, aggregation)
- `core/pdf_parser.py`: PDF text extraction and clinical data parsing (regex + LLM)

**Testing:**
- No test directory structure present (testing analysis shows minimal patterns)

## Naming Conventions

**Files:**
- `scraper/`: lowercase with underscore separation (`auth.py`, `patient_extractor.py`)
- `core/`: lowercase with underscore separation (`models.py`, `database.py`)
- CLI scripts: `run_*.py` (e.g., `run_extraction.py`, `run_dashboard.py`)
- Classes: PascalCase (`TasyBrowser`, `PatientExtractor`, `ExtractionOrchestrator`)
- Functions: snake_case (`extract_pdf_text`, `get_session_factory`)
- Constants: UPPER_SNAKE_CASE (date selectors, timeout values)

**Directories:**
- lowercase, no underscores preferred (scraper, core, config, data)
- exception: `.planning` (GSD convention)

**Database:**
- Model class: `PatientDB`, `ExtractionRunDB`, `ClinicalDataDB` (DB suffix for ORM models)
- Domain class: `Patient`, `ExtractionRun` (no suffix for Pydantic models)
- Table name: lowercase plural (`patients`, `extraction_runs`, `clinical_data`)

## Where to Add New Code

**New Feature (e.g., new extraction field):**
- Domain model update: `core/models.py:Patient` (add field with type + Optional)
- ORM model update: `core/database.py:PatientDB` (add Column)
- Extraction logic: `scraper/patient_extractor.py:extract()` or new method
- Repository update: `core/repository.py:upsert_patient()` (add field to copy list)
- Test: `tests/test_patient_extractor.py` (if testing structure added)

**New Extraction Step (e.g., extract from different page):**
- Create module: `scraper/new_crawler.py` (class inheriting Playwright patterns)
- Integrate into orchestrator: `scraper/orchestrator.py:run()` (add step in pipeline)
- Add selector registry: `config/selectors.py:NewPageSelectors` (isolate UI locators)
- Call from orchestrator with error handling and logging

**New Dashboard Page:**
- Create file: `dashboard/pages/new_page.py` (Streamlit page structure)
- Import in main app if needed: `dashboard/app.py`
- Follow Streamlit convention: pages/ subdirectory for multi-page apps

**New CLI Command:**
- Add to Typer app: `scripts/run_extraction.py` (use @app.command() decorator)
- Follow pattern: async function with typer.Option() for args
- Use PatientRepository for data access

**Database Query/Aggregation:**
- Add method to PatientRepository: `core/repository.py`
- Encapsulate SQLAlchemy session creation
- Return Pydantic models or pandas DataFrame

**Utility/Helper Function:**
- Shared helpers: `core/utils.py` (create if needed)
- Domain-specific helpers: Add to relevant module (e.g., regex in `scraper/patient_extractor.py`)

## Special Directories

**data/:**
- Purpose: Runtime-generated files (not version controlled)
- Generated: Yes (created by scripts/browser lifecycle)
- Committed: No (in .gitignore)
- Contents: `pep_pacientes.db` (SQLite), `pdfs/` (downloaded PDFs), `browser_profile/` (Playwright persistent context)

**data/browser_profile/:**
- Purpose: Playwright persistent browser profile (cookies, cache, local storage)
- Enables: Session reuse across runs (avoids repeated login)
- Lifecycle: Survives between CLI runs; cleared manually if needed

**.planning/codebase/:**
- Purpose: GSD (Get Shit Done) codebase documentation
- Generated: Yes (by GSD mapping commands)
- Committed: Yes (part of version control)
- Contents: ARCHITECTURE.md, STRUCTURE.md, CONVENTIONS.md, TESTING.md, CONCERNS.md

**.env (not committed):**
- Purpose: Runtime credentials and secrets
- Template: `.env.example` (safe defaults or placeholders)
- Required vars: PEP_USERNAME, PEP_PASSWORD, PEP_PASSWORD2, CLAUDE_API_KEY (for PDF parsing)
- Lifecycle: Created locally, never committed

## Import Patterns

**Standard ordering observed:**
```python
# 1. Standard library
import time
from datetime import date, datetime
from typing import Optional

# 2. Third-party
from playwright.sync_api import Page
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String

# 3. Local application
from config.settings import Settings
from core.models import Patient
from scraper.browser import TasyBrowser
```

**Path aliases:**
- Absolute imports from project root: `from config.settings import settings`
- No relative imports or path aliases observed
- sys.path manipulation in CLI scripts: `sys.path.insert(0, str(Path(__file__).resolve().parent.parent))`

## Dependency Boundaries

**Dependency flow (acyclic):**
```
CLI (scripts/)
  → Orchestrator (scraper/)
    → Browser, Auth, Crawler, Extractor, Interceptor (scraper/)
    → Repository (core/)
    → Models (core/)

Dashboard (dashboard/)
  → Repository (core/)
  → Models (core/)

PDF Parser (core/)
  → Models (core/)
  → Pydantic

Repository (core/)
  → Models (core/)
  → Database (core/)

Database (core/)
  → SQLAlchemy
```

**No circular dependencies.** Clear separation: scraper is independent of dashboard.

---

*Structure analysis: 2026-03-30*
