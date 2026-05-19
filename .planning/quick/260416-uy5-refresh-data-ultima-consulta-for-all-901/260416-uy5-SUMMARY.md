---
id: 260416-uy5
description: Refresh data_ultima_consulta for all 901 patients
status: complete
date: 2026-04-17
---

# Quick Task 260416-uy5 — Summary

## Outcome

New `data_ultima_consulta` column populated for **800/901 patients (88.8%)** by scraping each patient's "últimos atendimentos" page and selecting the most recent real consultation by Vinicius Carrera.

## Changes

- `core/models.py` — added `data_ultima_consulta: Optional[str]` to `Patient`
- `core/database.py` — added `data_ultima_consulta = Column(String)` to `PatientDB` and an idempotent `ALTER TABLE ... ADD COLUMN` migration inside `init_db()`
- `scripts/refresh_last_visit.py` — new Typer CLI using `TasyBrowser` + `TasyAuth`, selects the first row whose `medico_resp` contains "Vinicius Carrera" and whose `tipo` is not "Observação Contato" (accepted tipos: Seguimento, Inicial, Retorno, Consulta, Primeira Vez)

## Run results

- **Processed:** 898 patients (3 pre-populated in a test run)
- **Updated:** 797
- **No match:** 101 (patients with 0 rows on the page or only "Observação Contato" entries by Vinicius)
- **Errors:** 0
- **Unexpected tipo seen:** `Adendo de internação` (1 occurrence)

## Analytics

- Patients with `data_ultima_consulta` older than 364 days: **544** (previously 568 using the stale PDF date)
- `data_consulta_pdf` left untouched

## How to re-run

```bash
python scripts/refresh_last_visit.py            # only patients without the column set
python scripts/refresh_last_visit.py --force    # refresh everyone
python scripts/refresh_last_visit.py --limit 20 # small batch
```
