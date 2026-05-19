# Testing Patterns

**Analysis Date:** 2026-03-30

## Test Framework

**Status:** No testing framework currently implemented

**What would be required:**
- Test runner: `pytest` (commonly used for Python scraping projects)
- Assertion library: Built into `pytest`
- Mocking: `unittest.mock` (standard library) or `pytest-mock`
- Fixtures: `pytest` fixtures or manual setup/teardown

**Example Run Commands (for future implementation):**
```bash
pytest                          # Run all tests
pytest -v                       # Verbose output
pytest -k "test_extract"        # Run matching tests
pytest --cov=src                # Coverage report
pytest -x                       # Stop on first failure
pytest --tb=short               # Short traceback
```

## Test File Organization

**Current State:**
- No test files exist in codebase (`find /Users/vcscarrera/dev/PEP_pacientes -name "test_*.py"` returns empty)
- No `tests/` or `test/` directory exists

**Recommended Structure:**
```
project-root/
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Shared fixtures
│   ├── unit/
│   │   ├── test_models.py          # Data model validation
│   │   ├── test_repository.py      # Database operations
│   │   └── test_pdf_parser.py      # PDF extraction logic
│   ├── integration/
│   │   ├── test_browser_auth.py    # Browser + auth flow
│   │   ├── test_extraction.py      # Full pipeline
│   │   └── test_db_integration.py  # DB + repository
│   └── fixtures/
│       ├── sample_patients.json
│       └── sample_pdfs/
```

## Test Structure Patterns

**Expected Pattern (based on codebase structure):**

```python
import pytest
from unittest.mock import Mock, patch, MagicMock
from core.models import Patient, ExtractionStatus
from core.repository import PatientRepository

class TestPatientRepository:
    """Tests for PatientRepository operations."""

    @pytest.fixture
    def repo(self):
        """Create a test repository instance."""
        return PatientRepository()

    def test_upsert_patient_creates_new(self, repo):
        """Test creating a new patient record."""
        patient = Patient(
            paciente_id="12345",
            nome="Test Patient",
            extraction_status=ExtractionStatus.SUCCESS
        )

        repo.upsert_patient(patient)

        assert repo.patient_exists("12345")
        assert repo.get_patient_count() > 0

    def test_upsert_patient_updates_existing(self, repo):
        """Test updating an existing patient record."""
        patient = Patient(paciente_id="12345", nome="Original")
        repo.upsert_patient(patient)

        updated = Patient(
            paciente_id="12345",
            nome="Updated",
            email="test@example.com"
        )
        repo.upsert_patient(updated)

        assert repo.get_patient_count() == 1  # Not duplicated
```

## Mocking

**Framework:** Would use `unittest.mock` from standard library or `pytest-mock`

**Patterns:**

**Browser/Playwright mocking:**
```python
@patch('scraper.auth.TasyAuth')
def test_auto_login_success(mock_auth):
    """Test successful automated login."""
    mock_page = MagicMock()
    mock_page.url = "https://pep.oncologiador.com.br/login"

    # Mock the locators and interactions
    mock_locator = MagicMock()
    mock_locator.wait_for = MagicMock()
    mock_locator.fill = MagicMock()
    mock_page.locator.return_value = mock_locator

    auth = TasyAuth(mock_page, Settings())
    auth._auto_login()

    assert mock_locator.fill.called
```

**Repository/Database mocking:**
```python
@patch('core.database.get_session_factory')
def test_upsert_patient_uses_session(mock_session_factory):
    """Test that upsert uses session correctly."""
    mock_session = MagicMock()
    mock_session_factory.return_value = MagicMock(return_value=mock_session)

    repo = PatientRepository()
    patient = Patient(paciente_id="123", nome="Test")

    repo.upsert_patient(patient)

    assert mock_session.commit.called
    mock_session.add.assert_called()
```

**What to Mock:**
- Playwright `Page` object and locators (avoid actual browser calls)
- Database sessions (avoid creating actual SQLite files)
- REST API calls (mock `RestInterceptor`)
- File I/O for PDFs (provide mock PDF bytes)
- Settings configuration (use test config)

**What NOT to Mock:**
- Pydantic models (validate real data models)
- Enums like `ExtractionStatus`
- Core business logic (Repository methods should test real SQL queries with test DB)
- Parser logic (test regex patterns with real text samples)

## Fixtures and Factories

**Test Data Pattern:**

```python
# conftest.py - Shared test fixtures

import pytest
from datetime import datetime
from core.models import Patient, ExtractionStatus

@pytest.fixture
def sample_patient():
    """Create a sample patient for testing."""
    return Patient(
        paciente_id="642877",
        nome="João da Silva",
        telefone_celular="11987654321",
        email="joao@example.com",
        extraction_status=ExtractionStatus.SUCCESS
    )

@pytest.fixture
def sample_patient_partial():
    """Create a patient with missing data."""
    return Patient(
        paciente_id="642878",
        nome="Maria Santos",
        extraction_status=ExtractionStatus.PARTIAL,
        extraction_notes="Email not found"
    )

@pytest.fixture
def test_db(tmp_path):
    """Create isolated test database."""
    db_path = tmp_path / "test.db"
    from core.database import init_db

    with patch('config.settings.settings.db_path', db_path):
        init_db()
        yield db_path
```

**Location:**
- `tests/conftest.py`: Shared fixtures used across all tests
- `tests/fixtures/`: Static test data (sample PDFs, JSON, etc.)
- Per-test-class fixtures: Define inside test class if specific to that test

## Coverage

**Requirement:** Not enforced (no `pytest.ini` or `setup.cfg` with coverage threshold)

**To implement coverage:**
```bash
pip install pytest-cov
pytest --cov=core --cov=scraper --cov=config --cov-report=html
```

**Target areas for testing (by criticality):**
1. **Critical:** `core/repository.py` (database operations)
2. **Critical:** `core/models.py` (data validation)
3. **High:** `core/pdf_parser.py` (text extraction logic)
4. **High:** `scraper/auth.py` (login flow)
5. **High:** `scraper/patient_extractor.py` (extraction pipeline)
6. **Medium:** `scraper/orchestrator.py` (orchestration logic)
7. **Low:** `dashboard/app.py` (UI rendering, harder to test)

## Test Types

**Unit Tests:**
- Scope: Individual functions and methods
- Approach: Test in isolation with mocked dependencies
- Examples:
  - `test_get_field()` with various dict inputs
  - `test_extract_pdf_text()` with sample PDFs
  - `test_patient_exists()` with test database
  - `test_upsert_patient()` create vs update flows

**Integration Tests:**
- Scope: Multiple components working together
- Approach: Use test database, minimal mocking
- Examples:
  - `test_full_extraction_pipeline()` - orchestrator + extractor + repository
  - `test_pdf_parsing_and_storage()` - parser + repository
  - `test_browser_login_and_crawl()` - auth + browser + interceptor (with mocked page)

**E2E Tests:**
- Status: Not implemented or planned in codebase
- Would require: Actual browser instance (Playwright headed mode)
- Examples would include: Full login → patient extraction → dashboard display
- Challenge: Requires real PEP credentials, slow execution

## Common Patterns

**Async Testing:**
Not applicable (synchronous Playwright, no async/await)

**Error Testing:**

```python
def test_extraction_handles_missing_patient():
    """Test that extraction status = PARTIAL when patient data incomplete."""
    extractor = PatientExtractor(mock_page, mock_interceptor, settings)
    agenda_patient = AgendaPatient(
        paciente_id="123",
        nome="Test Patient"
        # Missing telefone_celular and email
    )

    result = extractor.extract(agenda_patient)

    assert result.extraction_status == ExtractionStatus.PARTIAL

def test_upsert_handles_database_error():
    """Test that repository raises on database failure."""
    with patch('core.database.get_session_factory') as mock_factory:
        mock_session = MagicMock()
        mock_session.commit.side_effect = Exception("DB Error")
        mock_factory.return_value.return_value = mock_session

        repo = PatientRepository()
        patient = Patient(paciente_id="123", nome="Test")

        with pytest.raises(Exception):
            repo.upsert_patient(patient)
```

**Modal/Browser Interaction Testing:**

```python
def test_handle_motivo_acesso_modal():
    """Test that 'Motivo do Acesso' modal is handled correctly."""
    mock_page = MagicMock()

    # Simulate modal appearing
    modal_locator = MagicMock()
    modal_locator.is_visible.return_value = True
    mock_page.locator.return_value = modal_locator

    extractor = PatientExtractor(mock_page, mock_interceptor, settings)
    result = extractor._handle_motivo_acesso()

    assert result is True
    assert mock_page.locator.called
```

## Test Dependencies

**Required packages for testing:**
```
pytest>=7.0
pytest-cov>=4.0          # Coverage measurement
pytest-mock>=3.10        # Mocking utilities
pytest-timeout>=2.1      # Timeout management for long-running tests
```

## CI/CD Testing

**Not configured in codebase** (no GitHub Actions, GitLab CI, etc.)

**Recommended setup:**
- Run `pytest` on every push
- Enforce minimum coverage (e.g., 80% for critical modules)
- Test both on Python 3.9+ (check `requirements.txt` for version)

---

*Testing analysis: 2026-03-30*
