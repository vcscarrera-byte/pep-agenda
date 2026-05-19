# Coding Conventions

**Analysis Date:** 2026-03-30

## Naming Patterns

**Files:**
- Module files use lowercase with underscores: `patient_extractor.py`, `agenda_crawler.py`, `pdf_parser.py`
- Packages use lowercase: `scraper/`, `core/`, `config/`, `dashboard/`
- Test files would follow pattern: `test_*.py` or `*_test.py` (none currently exist)

**Functions:**
- Snake_case for all function definitions: `extract_pdf_text()`, `_get_field()`, `_navigate_to_patient()`
- Private/internal functions prefixed with single underscore: `_clean_section()`, `_extract_between()`, `_handle_motivo_acesso()`
- Public methods follow snake_case: `extract()`, `upsert_patient()`, `ensure_logged_in()`

**Variables:**
- Snake_case for all variables: `paciente_id`, `telefone_celular`, `extraction_status`, `browser_data_dir`
- Portuguese domain terms used when appropriate: `pdf_dir`, `data_consulta_pdf`, `prontuario`
- Constant-like settings use UPPER_CASE with uppercase first: `base_url`, `api_url` in Settings class

**Classes:**
- PascalCase for all class names: `Patient`, `ExtractionStatus`, `PatientRepository`, `TasyAuth`, `PatientExtractor`
- Enum members in UPPER_CASE: `PENDING`, `SUCCESS`, `PARTIAL`, `ERROR`
- Database ORM classes suffixed with `DB`: `PatientDB`, `ClinicalDataDB`, `ExtractionRunDB`
- Data classes with descriptive names: `ClinicalData`, `AgendaPatient`, `ExtractionRun`

## Code Style

**Formatting:**
- No explicit formatter detected (no .prettierrc or similar)
- 4-space indentation (standard Python)
- Max line length appears to be ~100 characters (no enforced limit detected)
- Imports organized with blank lines between groups

**Linting:**
- No linting configuration found (.eslintrc, pylintrc, etc.)
- No type checking enforced (uses Optional, Union but no mypy config)

## Import Organization

**Order:**
1. Standard library imports: `import json`, `from datetime import datetime`, `from pathlib import Path`
2. Third-party imports: `from playwright.sync_api import Page`, `from pydantic import BaseModel`, `from sqlalchemy import ...`
3. Blank line separator
4. Local application imports: `from config.settings import Settings`, `from core.models import Patient`, `from scraper.auth import TasyAuth`

**Path Aliases:**
- No aliases detected (no `from . import` patterns or `@` prefixes)
- Absolute imports used throughout: `from config.settings import ...`, `from core.repository import ...`

**Module exports:**
- No `__all__` defined in any module
- Barrel files not used (each import is explicit)

## Error Handling

**Patterns:**
- Try/except blocks used for browser operations and network failures: `try: self.page.goto(...) except Exception as e:`
- Generic `Exception` catching common; error context provided via `console.print()` with rich formatting
- No custom exception classes defined
- Fallback logic for auth failures: attempts auto-login, falls back to manual login
- Silent exception handling in destructive operations: `try: except Exception: pass` for modal dismissal

**Example pattern from `auth.py`:**
```python
try:
    pin_input = self.page.locator('input[name="password_pin"]')
    pin_input.wait_for(state="visible", timeout=8000)
    pin_input.fill(self.settings.password2)
except Exception:
    console.print("[yellow]Campo PIN nao apareceu - tentando sem ele.[/yellow]")
```

## Logging

**Framework:** `rich.console.Console` for all output

**Patterns:**
- Initialize console at module level: `console = Console()` in each scraper/core module
- Color-coded output: `[green]`, `[yellow]`, `[red]`, `[cyan]`, `[dim]`, `[bold]`
- Messages include context and status: `console.print(f"[cyan]Extraindo... {nome}[/cyan]")`
- Progress tracking with rich.progress: `Progress`, `BarColumn`, `TextColumn`, `TimeRemainingColumn`
- No traditional logging framework (no logging.py imports)

**Logging locations:**
- `scraper/auth.py`: Login status and session checks
- `scraper/orchestrator.py`: Extraction pipeline summary with `===` borders
- `scraper/patient_extractor.py`: Per-patient extraction status
- `core/pdf_parser.py`: PDF parsing issues via `console.print()`

## Comments

**When to Comment:**
- Module docstrings for complex components: `"""Parser híbrido de PDFs de consulta PEP Oncologia D'Or..."`
- Class docstrings for public classes: `"""Handles automated login with credentials from .env."""`
- Complex logic sections commented: `# Step 1: Navigate to patient page`, `# Pre-populate from agenda data`
- Section separators with comment lines: `# ------------------------------------------------------------------`

**JSDoc/TSDoc:**
- Not applicable (Python project)
- Pydantic model docstrings used: `class Patient(BaseModel): """Patient record extracted from PEP...."""`
- Dataclass field descriptions via comments above fields

## Function Design

**Size:**
- Methods typically 30-60 lines
- Extraction orchestrator is larger (150+ lines) but highly structured with clear phases
- Helper functions kept small: `_get_field()` ~10 lines, `_clean_section()` ~15 lines

**Parameters:**
- Explicit parameter types where possible: `def __init__(self, page: Page, settings: Settings):`
- Optional parameters with defaults: `jwt_token: str | None = None`, `limit: int = 0`
- Related parameters grouped: `start_date: date | None = None, end_date: date | None = None`
- Settings/configuration injected via constructor: `self.settings = settings or Settings()`

**Return Values:**
- Explicit return types used: `-> Patient`, `-> bool`, `-> None`, `-> Optional[ExtractionRun]`
- Multiple returns via tuple: `return ExtractionRun(...), success_count` (not observed but pattern used with tuples)
- None for void operations: `def update_run(self, run: ExtractionRun) -> None:`

## Module Design

**Exports:**
- All public classes and functions are implicitly public (no `_` prefix)
- Entry points are scripts: `scripts/run_extraction.py`, `scripts/run_dashboard.py`
- No `__init__.py` exports defined (mostly empty init files)

**Barrel Files:**
- Dashboard uses relative imports: `sys.path.insert(0, str(Path(__file__).resolve().parent.parent))`
- Core modules explicit about dependencies: `from core.database import get_session_factory`

## Type Annotations

**Usage:**
- Optional types: `Optional[str]`, `str | None` (mixed Python 3.9 and 3.10+ syntax)
- Union types for status: `ExtractionStatus` enum for type safety
- Pydantic models for data validation: `Patient(BaseModel)`, `ClinicalData(BaseModel)`
- SQLAlchemy ORM types: `Column(String)`, `Column(Integer)`, `Column(DateTime)`

**Pattern:**
```python
def extract(self, agenda_patient: AgendaPatient) -> Patient:
    """Extract simplified data for a single patient."""
    pid = agenda_patient.paciente_id
    notes: list[str] = []
    patient = Patient(paciente_id=pid, nome=agenda_patient.nome)
```

## Enums and Constants

**Status tracking:**
- `ExtractionStatus` enum in `core/models.py`: PENDING, SUCCESS, PARTIAL, ERROR
- Settings stored in Pydantic BaseSettings class: `config/settings.py`

**Selectors:**
- HTML/CSS selectors stored in configuration: `config/selectors.py` (not examined but referenced)
- Date input selector as class constant: `DATE_INPUT_SELECTOR = 'input[placeholder="dd/mm/aaaa"]'`

---

*Convention analysis: 2026-03-30*
