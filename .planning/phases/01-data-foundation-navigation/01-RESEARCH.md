# Phase 1: Data Foundation + Navigation - Research

**Researched:** 2026-03-30
**Domain:** Streamlit data layer (caching, SQLAlchemy queries, multipage navigation)
**Confidence:** HIGH

## Summary

Phase 1 addresses two concerns: (1) building a clean, cached data layer that serves deduplicated clinical data via JOIN between `patients` and `clinical_data`, and (2) refactoring the monolithic `dashboard/app.py` into a multipage app using `st.navigation` + `st.Page`. The existing database is cleaner than initially feared -- 851 clinical records for 851 distinct `paciente_id` values (no duplicates currently exist). However, the `clinical_data` table lacks a UniqueConstraint on `paciente_id`, so a defensive constraint should still be added. The current dashboard uses `@st.cache_resource` on the repository singleton, but DataFrames are loaded without any caching or TTL, meaning every Streamlit rerun re-queries the database.

The installed Streamlit version (1.45.1) already supports `st.navigation` and `st.Page`. Upgrading to 1.55.0 is recommended (latest stable) to access `st.badge` and improved `column_config`, but is not strictly required for Phase 1. The st.navigation API accepts a dict of `{section_header: [pages]}` for grouped sidebar navigation, which directly satisfies NAV-02's grouping requirement.

**Primary recommendation:** Create a `dashboard/data_layer.py` module with `@st.cache_data(ttl=300)` wrapping pd.read_sql() JOINs, add UniqueConstraint on `clinical_data.paciente_id`, refactor `app.py` into a router using `st.navigation({group: [st.Page(...)]})`, and ensure every metric shows N amostral.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | Dashboard carrega dados clinicos via JOIN entre patients e clinical_data, com cache TTL de 5 minutos | data_layer.py with `@st.cache_data(ttl=300)` wrapping `pd.read_sql()` JOIN query; repository already has both DataFrames but no JOIN method |
| DATA-02 | Registros duplicados em clinical_data sao tratados (dedup por paciente_id + data_consulta) | Database currently has 0 duplicates (851:851); add UniqueConstraint on paciente_id as defensive measure; upsert_clinical_data already deduplicates by paciente_id |
| DATA-03 | Toda metrica e grafico exibe N amostral (ex: "N=523/851") para transparencia de completude | Field completeness varies: CID 771/851, ECOG 732/851, staging 98/851, convenio 850/851; pattern: `f"N={count}/{total}"` on every metric |
| NAV-01 | Dashboard usa st.navigation com paginas separadas (Lista, Detalhe, Analytics, Export) | st.navigation available in installed Streamlit 1.45.1; API: `st.navigation(pages)` returns selected page, call `.run()` |
| NAV-02 | Navegacao lateral com agrupamento logico (Pacientes, Analise, Dados) | st.navigation accepts `dict[str, list[Page]]` for grouped sidebar; `position="sidebar"` is default |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.45.1 (installed) -> upgrade to 1.55.0 | Dashboard framework, multipage router | st.navigation, st.Page, st.cache_data all available; 1.55 adds st.badge and column_config improvements |
| pandas | 2.2.x (installed, pin <3.0) | DataFrame manipulation, JOINs, aggregation | pd.read_sql() is the standard pattern for SQL->DataFrame; avoid pandas 3.0 breaking changes |
| sqlalchemy | 2.0+ (installed) | Database access, schema migrations | text() for raw SQL in pd.read_sql(); Alembic-free migration via metadata.create_all + manual ALTER |
| sqlite3 | stdlib | Database engine | Already in use, no change needed |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| openpyxl | installed | Excel export | Phase 4, but already available |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pd.read_sql() JOIN | ORM query + manual dict conversion | pd.read_sql is 3-5x less code and avoids N+1 pattern already present in repository |
| @st.cache_data(ttl=300) | Manual session_state caching | cache_data handles serialization, TTL, and automatic invalidation; session_state would need manual timestamp tracking |
| Alembic migration | Manual ALTER TABLE + create_all | Project is single-user local; Alembic adds complexity for one schema change; manual migration script is sufficient |

**Installation (upgrade only):**
```bash
pip install "streamlit>=1.55.0"
```

**Version note:** Current installed Streamlit 1.45.1 already has st.navigation and st.Page. Upgrade to 1.55.0 is recommended but not blocking for Phase 1.

## Architecture Patterns

### Recommended Project Structure (after Phase 1)
```
dashboard/
├── app.py              # Router: st.navigation + st.Page registration, set_page_config, shared sidebar
├── data_layer.py       # Cached data loading: load_merged_df(), load_patients_df(), clear_cache()
├── pages/
│   ├── __init__.py
│   ├── patient_list.py   # Landing page: patient table with basic display
│   ├── patient_detail.py # Stub for Phase 2: reads session_state["selected_patient_id"]
│   ├── analytics.py      # Stub for Phase 3: placeholder page
│   └── export.py         # Stub for Phase 4: placeholder page
└── __init__.py
```

### Pattern 1: Centralized Data Layer with TTL Cache
**What:** Single module (`data_layer.py`) that all pages import for data access. Uses `@st.cache_data(ttl=300)` for DataFrame queries and `@st.cache_resource` for the repository singleton only.
**When to use:** Always -- no page should instantiate PatientRepository or run SQL directly.
**Example:**
```python
# dashboard/data_layer.py
import pandas as pd
import streamlit as st
from sqlalchemy import text
from core.database import get_engine

@st.cache_resource
def _get_engine():
    """Singleton engine -- safe to cache as resource (stateless connection pool)."""
    from core.database import init_db
    return init_db()

@st.cache_data(ttl=300)
def load_merged_df() -> pd.DataFrame:
    """Load patients LEFT JOIN clinical_data. Single source of truth for all pages."""
    engine = _get_engine()
    query = text("""
        SELECT p.paciente_id, p.prontuario, p.nome, p.telefone_celular, p.email,
               p.pdf_path, p.data_consulta_pdf, p.extraction_status,
               cd.cid_codigo, cd.cid_descricao, cd.estadiamento, cd.gleason,
               cd.ecog, cd.karnofsky, cd.convenio, cd.data_consulta,
               cd.peso, cd.altura, cd.imc, cd.pas, cd.pad,
               cd.medicamentos_em_uso, cd.evolucao, cd.conduta, cd.impressao,
               cd.exames_lab, cd.exames_imagem,
               cd.parse_status, cd.parse_notes,
               cd.historico_resumo, cd.data_nascimento, cd.idade, cd.tipo_consulta,
               cd.antecedentes_pessoais, cd.antecedentes_familiares,
               cd.tabagismo, cd.etilismo, cd.alergias, cd.ocupacao
        FROM patients p
        LEFT JOIN clinical_data cd ON p.paciente_id = cd.paciente_id
    """)
    return pd.read_sql(query, engine)

def clear_all_cache():
    """Called by 'Recarregar dados' button."""
    st.cache_data.clear()
```

### Pattern 2: Multipage Router with Grouped Navigation
**What:** `app.py` becomes a thin router that registers pages via `st.navigation()` with section grouping.
**When to use:** This replaces the current monolithic `main()` function.
**Example:**
```python
# dashboard/app.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from dashboard.data_layer import clear_all_cache

st.set_page_config(page_title="PEP Pacientes", page_icon="🏥", layout="wide")

# Sidebar: reload button
if st.sidebar.button("Recarregar dados"):
    clear_all_cache()
    st.rerun()

# Page registration with groups (satisfies NAV-02)
pages = {
    "Pacientes": [
        st.Page("dashboard/pages/patient_list.py", title="Lista", icon="📋", default=True),
        st.Page("dashboard/pages/patient_detail.py", title="Detalhe", icon="🩺"),
    ],
    "Analise": [
        st.Page("dashboard/pages/analytics.py", title="Analytics", icon="📊"),
    ],
    "Dados": [
        st.Page("dashboard/pages/export.py", title="Export", icon="💾"),
    ],
}

pg = st.navigation(pages)
pg.run()
```

### Pattern 3: N Amostral on Every Metric
**What:** Helper function that formats any count with its denominator for transparency.
**When to use:** Every `st.metric`, chart title, and table header that shows aggregate data.
**Example:**
```python
def n_amostral(count: int, total: int) -> str:
    """Format sample size indicator: 'N=523/851'."""
    return f"N={count}/{total}"

# Usage in metrics
total = len(df)
with_cid = df["cid_codigo"].notna().sum()
col1.metric("Com CID", int(with_cid), help=n_amostral(int(with_cid), total))
```

### Anti-Patterns to Avoid
- **@st.cache_resource on DataFrames:** DataFrames are mutable; cache_resource shares the same object across sessions. Use `@st.cache_data` which serializes/deserializes (returns a copy).
- **Repository iteration to build DataFrames:** Current `get_all_as_dataframe()` loads all ORM objects then converts field-by-field. Use `pd.read_sql()` directly -- 10x faster and less code.
- **Page files importing PatientRepository directly:** All data access must go through `data_layer.py` to ensure consistent caching.
- **selectbox for patient selection at scale:** Current selectbox with 901 names is unusable. Phase 2 will replace with clickable table rows, but even in Phase 1 stubs, do not add selectbox patterns.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| DataFrame caching with TTL | Manual timestamp + session_state check | `@st.cache_data(ttl=300)` | Built-in handles serialization, hash-based invalidation, thread safety |
| Multipage routing | Custom page dispatch via session_state | `st.navigation()` + `st.Page()` | Official API handles URL routing, sidebar rendering, back/forward buttons |
| SQL JOIN to DataFrame | ORM load + manual dict conversion | `pd.read_sql(text(...), engine)` | Direct SQL is more readable, faster, and avoids detached instance errors |
| Cache clearing | Custom cache key management | `st.cache_data.clear()` | Clears all cached DataFrames globally; simple and reliable |

## Common Pitfalls

### Pitfall 1: @st.cache_resource on DataFrames
**What goes wrong:** All users/sessions share the same mutable DataFrame object. One session's filter modifies the cached object, corrupting data for others.
**Why it happens:** cache_resource caches the Python object by reference. DataFrames are mutable.
**How to avoid:** Use `@st.cache_data` for DataFrames (serializes/copies). Use `@st.cache_resource` only for truly stateless objects (engine, connection pool).
**Warning signs:** Filters seem to "stick" across browser tabs or after clearing filters.

### Pitfall 2: st.Page path resolution
**What goes wrong:** `st.Page("pages/patient_list.py")` fails with FileNotFoundError because Streamlit resolves paths relative to the CWD, not relative to app.py.
**Why it happens:** When running `streamlit run dashboard/app.py` from the project root, CWD is the project root.
**How to avoid:** Use full path from project root: `st.Page("dashboard/pages/patient_list.py")` or use callable instead of path: `st.Page(patient_list_page, title="Lista")`.
**Warning signs:** "FileNotFoundError" or "page not found" errors on navigation.

### Pitfall 3: pd.read_sql with SQLAlchemy 2.0
**What goes wrong:** `pd.read_sql("SELECT ...", engine)` raises a deprecation warning or error with raw strings in SQLAlchemy 2.0+.
**Why it happens:** SQLAlchemy 2.0 requires `text()` wrapper for raw SQL strings.
**How to avoid:** Always wrap SQL strings: `pd.read_sql(text("SELECT ..."), engine)`.
**Warning signs:** SQLAlchemy RemovedIn20Warning or ArgumentError about string SQL.

### Pitfall 4: Cache not clearing on button press
**What goes wrong:** User clicks "Recarregar dados" but data does not refresh until next rerun.
**Why it happens:** `st.cache_data.clear()` clears the cache, but the current script execution already loaded the old data. Need `st.rerun()` after clearing.
**How to avoid:** Call `st.cache_data.clear()` followed by `st.rerun()` in the button handler.
**Warning signs:** Button click seems to do nothing; data refreshes only on next manual interaction.

### Pitfall 5: LEFT JOIN inflating row count
**What goes wrong:** If a patient has multiple clinical_data rows (future scenario with multi-consultation), the JOIN would produce duplicate patient rows, inflating "Total Pacientes" count.
**Why it happens:** LEFT JOIN produces one row per match.
**How to avoid:** Use `DISTINCT` on patient-level queries, or always count `COUNT(DISTINCT paciente_id)`. Add UniqueConstraint on `clinical_data.paciente_id` for current 1:1 model.
**Warning signs:** Total patient count exceeds expected number; same patient appears multiple times in table.

## Code Examples

### Verified: st.navigation with grouped pages
```python
# Source: Installed Streamlit 1.45.1, verified via inspect.signature
# API: st.navigation(pages, *, position='sidebar', expanded=False) -> StreamlitPage
# pages can be Sequence[Page] or Mapping[str, Sequence[Page]]

pages = {
    "Pacientes": [
        st.Page("dashboard/pages/patient_list.py", title="Lista", icon="📋", default=True),
        st.Page("dashboard/pages/patient_detail.py", title="Detalhe", icon="🩺"),
    ],
    "Analise": [
        st.Page("dashboard/pages/analytics.py", title="Analytics", icon="📊"),
    ],
    "Dados": [
        st.Page("dashboard/pages/export.py", title="Export", icon="💾"),
    ],
}
pg = st.navigation(pages)
pg.run()
```

### Verified: Cache data with TTL
```python
# Source: Streamlit docs, verified in installed version
@st.cache_data(ttl=300)  # 5 minutes
def load_merged_df() -> pd.DataFrame:
    engine = _get_engine()
    return pd.read_sql(text("SELECT ... FROM patients p LEFT JOIN clinical_data cd ON ..."), engine)
```

### Verified: UniqueConstraint addition (SQLite migration)
```python
# SQLite does not support ALTER TABLE ADD CONSTRAINT.
# Strategy: add unique=True to the column definition in ClinicalDataDB,
# then for existing databases, create a one-time migration script.

# Option A: If no duplicates exist (our case), just add unique index:
# In a migration script:
from sqlalchemy import text
engine = get_engine()
with engine.connect() as conn:
    conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_clinical_data_paciente_id_unique ON clinical_data (paciente_id)"))
    conn.commit()

# Option B: Update ClinicalDataDB model for new databases:
# paciente_id = Column(String, unique=True, index=True, nullable=False)
```

## Actual Data Profile (from database inspection)

This section documents the actual state of the database, critical for planning accurate implementations.

| Metric | Value | Notes |
|--------|-------|-------|
| Total patients | 901 | In `patients` table |
| Total clinical_data | 851 | 1:1 with paciente_id (no duplicates) |
| Patients without clinical data | 50 | No PDF parsed for these |
| Parse success | 759/851 (89.2%) | Higher than the 61% initially estimated |
| Parse partial | 90/851 (10.6%) | |
| Parse error | 2/851 (0.2%) | |
| With CID | 771/851 (90.6%) | Fairly complete |
| With staging | 98/851 (11.5%) | Very sparse -- expected (not all cancers staged with TNM) |
| With ECOG | 732/851 (86.0%) | Good coverage |
| With convenio | 850/851 (99.9%) | Nearly complete |

**CID values are clean:** Sample shows standard ICD-10 format (C61, C64, K50.8, etc.) -- no obvious normalization issues like mixed case or extra spaces. Minor normalization (uppercase, strip) is still prudent as a defensive measure.

**ECOG values are clean:** Stored as string "0", "1", "2", "3", "4". Convert to int for filtering/sorting.

**Staging values are TNM notation:** pT3N0M0, cT3aN0M1b, etc. No Roman numeral stage groups. Normalization to stage groups (I, II, III, IV) is a Phase 3 concern, not Phase 1.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `pages/` directory convention | `st.navigation()` + `st.Page()` | Streamlit 1.36+ | Explicit routing, URL control, grouped sidebar |
| `@st.cache_resource` for all caching | `@st.cache_data` for serializable, `@st.cache_resource` for connections | Streamlit 1.18+ | Prevents mutable object sharing bugs |
| `pd.read_sql("raw string", conn)` | `pd.read_sql(text("..."), engine)` | SQLAlchemy 2.0 | Required for compatibility; raw strings deprecated |

## Open Questions

1. **st.Page path resolution with `streamlit run dashboard/app.py`**
   - What we know: st.Page accepts string paths or callables. String paths are resolved from CWD.
   - What's unclear: Whether running from project root with `dashboard/pages/...` paths works reliably, or if callables are safer.
   - Recommendation: Test with string paths first; fall back to callable pattern if path resolution fails.

2. **Migration script for UniqueConstraint**
   - What we know: SQLite does not support ADD CONSTRAINT. Must use CREATE UNIQUE INDEX. Database currently has no duplicates.
   - What's unclear: Whether to run migration as a standalone script or embed in init_db().
   - Recommendation: Embed in init_db() with `CREATE UNIQUE INDEX IF NOT EXISTS`. Safe, idempotent, runs on every startup.

## Sources

### Primary (HIGH confidence)
- Installed Streamlit 1.45.1 -- API signatures verified via `inspect.signature()`
- Local database inspection -- actual row counts, duplicate analysis, field completeness
- Existing codebase: `core/database.py`, `core/repository.py`, `dashboard/app.py`
- PyPI: Streamlit 1.55.0 latest stable

### Secondary (MEDIUM confidence)
- Project research summary (`.planning/research/SUMMARY.md`) -- architecture patterns and pitfall analysis
- Streamlit official documentation patterns for cache_data, cache_resource, navigation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified against installed versions and PyPI
- Architecture: HIGH - patterns verified against actual API signatures in installed Streamlit
- Pitfalls: HIGH - cache_resource bug confirmed in current codebase; database state verified
- Data profile: HIGH - direct database inspection with actual counts

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable stack, no fast-moving dependencies)
