# Technology Stack

**Analysis Date:** 2026-03-30

## Languages

**Primary:**
- Python 3.x - Full project (scraper, PDF parser, dashboard, CLI)

## Runtime

**Environment:**
- Python 3.x (standard CPython)

**Package Manager:**
- pip
- Lockfile: `requirements.txt` (present)

## Frameworks

**Core:**
- Streamlit 1.30+ - Web dashboard (`dashboard/app.py`)
- Typer - CLI framework for command-line interface (`scripts/run_extraction.py`)

**Browser Automation:**
- Playwright 1.40+ - Headless browser control for web scraping (`scraper/browser.py`)

**Data & Database:**
- SQLAlchemy 2.0+ - ORM for database abstraction (`core/database.py`)
- SQLite3 - Local database (via SQLAlchemy)
- Pydantic 2.0+ - Data validation and settings management (`config/settings.py`, `core/models.py`)
- Pydantic Settings 2.0+ - Environment-based configuration

**PDF Processing:**
- pdfplumber - PDF text extraction and parsing (`core/pdf_parser.py`)

**Data Processing:**
- pandas 2.0+ - DataFrames for data manipulation (`dashboard/app.py`)
- openpyxl - Excel export (`dashboard/app.py`)

**Utilities:**
- rich - Terminal output formatting and progress bars (console, tables, logging)
- python-dateutil - Date parsing and manipulation

## Key Dependencies

**Critical:**
- `playwright>=1.40` - Browser automation for PEP Oncologia D'Or scraping
- `pydantic>=2.0` + `pydantic-settings>=2.0` - Configuration and data validation
- `sqlalchemy>=2.0` - ORM for persistent data storage
- `pdfplumber` - PDF text extraction from clinical documents
- `streamlit>=1.30` - Dashboard web interface

**Infrastructure:**
- `rich` - CLI formatting, progress indicators, console output
- `typer` - CLI command framework
- `python-dotenv` - Environment variable loading

## Configuration

**Environment:**
- `.env` file (present, not committed)
- `.env.example` file with all required variables
- Pydantic Settings class in `config/settings.py` - validates at startup

**Key Environment Variables:**
```
PEP_BASE_URL=https://pep.oncologiador.com.br
PEP_API_URL=https://pep-api.oncologiador.com.br
PEP_MEDICO_ID=530052
PEP_REQUEST_DELAY=1.5
PEP_DB_PATH=data/pep_pacientes.db
PEP_BROWSER_DATA_DIR=data/browser_profile
PEP_USERNAME=[optional for automated login]
PEP_PASSWORD=[optional for automated login]
PEP_PASSWORD2=[optional for PIN/2FA]
```

**Build:**
- No build system required (pure Python)
- `scripts/run_dashboard.py` - Entry point for Streamlit dashboard
- `scripts/run_extraction.py` - Entry point for CLI extraction

## Platform Requirements

**Development:**
- Python 3.8+
- Chromium/Chrome browser (Playwright manages this)
- ~500MB disk space for browser profile and PDFs

**Production:**
- Python 3.8+
- Chromium/Chrome binary (Playwright installs via `playwright install`)
- Local filesystem for SQLite database and PDF storage
- Environment variables configured (no secrets in code)

---

*Stack analysis: 2026-03-30*
