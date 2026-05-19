# External Integrations

**Analysis Date:** 2026-03-30

## APIs & External Services

**PEP Oncologia D'Or (Tasy):**
- Web Interface: https://pep.oncologiador.com.br
  - Purpose: Patient agenda, consultation data extraction, PDF downloads
  - Auth: Session-based via automated browser login (username + password + optional PIN)
  - Implementation: Playwright browser automation (`scraper/browser.py`, `scraper/auth.py`)

- REST API: https://pep-api.oncologiador.com.br
  - Purpose: Structured JSON data for patients, exams, clinical data
  - Auth: Bearer JWT token (captured during browser login via route interception)
  - Implementation: Network interception (`scraper/interceptor.py`)
  - Usage: `RestInterceptor.wait_for()` pattern to capture API responses

## Data Storage

**Databases:**
- SQLite 3
  - Connection: Local file at `data/pep_pacientes.db` (configurable via `PEP_DB_PATH`)
  - Client: SQLAlchemy ORM 2.0+
  - Tables: `patients`, `clinical_data`, `extraction_runs`

**File Storage:**
- Local filesystem only
  - PDF downloads: `data/pdfs/` (configurable via `config/settings.py`)
  - Browser profile: `data/browser_profile/` (cached Chromium profile for session reuse)

**Caching:**
- None detected

## Authentication & Identity

**Auth Provider:**
- Custom (no third-party provider)
  - Implementation: Interactive browser login
  - Method: Username + password + optional PIN (2FA)
  - Session: Persistent browser context stored in `data/browser_profile/`
  - Token capture: JWT Bearer token extracted from API requests during login

**Credential Storage:**
- Environment variables (recommended)
  - `PEP_USERNAME` - Optional (leave empty for manual login)
  - `PEP_PASSWORD` - Optional (leave empty for manual login)
  - `PEP_PASSWORD2` - Optional PIN/2FA code
- Manual login fallback if env vars not provided

## Monitoring & Observability

**Error Tracking:**
- None detected

**Logs:**
- Console output via `rich` library
- No persistent logging configured
- Status messages printed to terminal during extraction
- Parse errors logged to `extraction_notes` field in database

## CI/CD & Deployment

**Hosting:**
- Local development only (no cloud deployment detected)
- Runs on developer's machine with Chromium browser

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars (see `.env.example`):**
- `PEP_BASE_URL` - Base web URL for PEP Oncologia D'Or
- `PEP_API_URL` - API endpoint for structured data
- `PEP_MEDICO_ID` - Physician ID in Tasy system (default: 530052)
- `PEP_REQUEST_DELAY` - Delay between requests (default: 1.5s)
- `PEP_DB_PATH` - Local SQLite database path
- `PEP_BROWSER_DATA_DIR` - Persistent browser profile location

**Optional credentials (for automated login):**
- `PEP_USERNAME` - Tasy login username
- `PEP_PASSWORD` - Tasy login password
- `PEP_PASSWORD2` - Tasy PIN/2FA code

**Secrets location:**
- `.env` file (git-ignored, local only)
- Not committed to repository

## Webhooks & Callbacks

**Incoming:**
- None detected

**Outgoing:**
- None detected

## Network Requests

**Browser Automation:**
- Playwright manages all HTTP/HTTPS requests via headless Chromium
- Route interception pattern for capturing API responses without direct HTTP client
- All requests go through authenticated browser session

**No external HTTP clients used:**
- No `requests`, `httpx`, or `aiohttp` libraries
- All network traffic mediated through Playwright Page object

---

*Integration audit: 2026-03-30*
