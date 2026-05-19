# Feature Landscape: Clinical Data Views for PEP Pacientes Dashboard

**Domain:** Clinical oncology patient panel dashboard (single-physician, read-only, local)
**Researched:** 2026-03-30
**Overall confidence:** HIGH (features derived from existing data model + oncology domain standards)

## Context

The dashboard already has: patient list, basic contact metrics, PDF download, CSV/Excel export. The `clinical_data` table contains 30+ fields already parsed from consultation PDFs (CID, staging, Gleason, ECOG, Karnofsky, vitals, labs, imaging, medications, clinical history, impression, conduta). **The data exists -- it just needs to be surfaced.**

This is a single-physician tool for reviewing their own patient panel. It is NOT an EMR, not multi-user, not a clinical trial platform. Features should optimize for rapid clinical lookup and panel-level analytics.

## Table Stakes

Features the clinician expects. Without these, the dashboard adds no value over reading PDFs manually.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Clinical detail view per patient** | Doctor selects patient, sees all parsed clinical data (CID, staging, ECOG, vitals, meds, labs, imaging, impression, conduta) in structured layout | Medium | Replace current minimal detail pane. Two-column layout: left = demographics + diagnosis, right = clinical data. Expandable sections for long text (evolucao, conduta). |
| **CID distribution chart** | Understand case mix at a glance -- how many prostate, kidney, bladder, etc. | Low | Bar chart or pie chart of `cid_codigo` grouped. Top-level metric card showing most common CID. |
| **Clinical filters: CID** | "Show me all my prostate cancer patients" -- the most basic clinical query | Low | Sidebar multiselect on `cid_codigo` or `cid_descricao`. |
| **Clinical filters: convenio** | "Show me all Unimed patients" -- administrative necessity | Low | Sidebar multiselect on `convenio`. |
| **Patient table with clinical columns** | Current table only shows contact info. Must show CID, staging, ECOG, convenio, data_consulta alongside name | Low | Add columns from clinical_data join. Sortable. |
| **Enriched export (CSV/Excel)** | Export must include ALL clinical fields, not just contact data | Low | Join patients + clinical_data for export. Critical for research use and MAVI integration later. |
| **Clinical metrics cards** | Top-level numbers: total patients, with CID, with staging, with ECOG, parse success rate | Low | Extend existing metric row. Shows data completeness at a glance. |
| **ECOG distribution** | Performance status distribution is fundamental -- identifies patients needing closer attention | Low | Simple bar chart. ECOG 0-4 scale, small number of categories. |

## Differentiators

Features that elevate the dashboard from "data viewer" to "clinical intelligence tool." Not expected, but highly valued by an oncologist managing a panel.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Staging distribution by CID** | "What stage are my prostate cancer patients?" -- enables case mix analysis for research abstracts, presentations, institutional reporting | Medium | Grouped bar chart: CID on x-axis, staging groups as bars. Requires parsing staging into standard groups (I, II, III, IV). |
| **Clinical filters: ECOG, staging, Gleason** | Multi-dimensional filtering: "Show ECOG >= 2 prostate patients with Gleason >= 8" -- identifies high-risk patients | Medium | Additional sidebar filters. ECOG as range slider, Gleason as multiselect, staging as multiselect. |
| **Clinical filters: medicamento** | "Which patients are on enzalutamide?" -- practical for drug-specific follow-up, adverse event monitoring | Medium | Text search on `medicamentos_em_uso` field. Fuzzy matching helpful since meds are free-text. |
| **Data completeness dashboard** | Shows which fields are populated per patient -- identifies incomplete records needing re-parsing or manual review | Medium | Heatmap or completeness percentage per patient. Highlights gaps. Helps prioritize which PDFs to re-extract. |
| **Alertas / flags** | Flag patients with: ECOG >= 3, missing CID, no recent consultation, parse errors | Medium | Color-coded indicators in patient table. Summary count in metrics bar. Configurable thresholds. |
| **Quick patient search (global)** | Type-ahead search across name, CID, prontuario -- instant access to any patient | Low | Single search box at top, searches multiple fields. Streamlit `text_input` with filtered dataframe. |
| **Gleason distribution** | For urologic oncology practice -- Gleason score distribution (6, 7, 8-10) is key case mix indicator | Low | Only relevant for prostate patients. Filter to CID C61 automatically. |
| **Convenio analytics** | Distribution of insurance providers, cross-tabbed with CID -- useful for administrative and research planning | Low | Grouped bar or table. Helps understand payer mix per tumor type. |
| **BMI / vitals overview** | Panel-level view of weight, BMI, blood pressure distributions -- identifies patients with nutritional risk | Medium | Histogram or box plots. Flag underweight (BMI < 18.5) and obese (BMI > 30) patients. |

## Anti-Features

Features to deliberately NOT build. Each would add complexity without serving the single-physician, read-only, local use case.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Treatment timeline / Gantt chart** | Data only has last consultation PDF per patient, not longitudinal treatment history. Would show misleading single-point "timelines." | Wait for multi-consultation extraction (future milestone). Show `data_consulta` as simple date field for now. |
| **Lab trend graphs per patient** | Lab data is JSON from a single consultation snapshot, not longitudinal series. Trend with one data point is meaningless. | Display lab values as a formatted table within patient detail. Flag abnormal values if feasible. |
| **Drug interaction checking** | Out of scope -- this is a dashboard, not a prescribing system. `medicamentos_em_uso` is free-text, not codified. | Display medications as-is. Leave clinical decision support to the EMR (PEP/Tasy). |
| **Predictive analytics / ML models** | Premature -- 901 patients with single-snapshot data is insufficient for meaningful predictions. Adds false confidence. | Focus on descriptive analytics (distributions, counts, completeness). Predictive models are a future milestone after longitudinal data. |
| **Multi-user access / roles** | Single physician, local use. Authentication and RBAC add complexity with zero value. | Keep it a local Streamlit app. No login screen. |
| **Data editing / write-back** | Source of truth is PEP. Editing in dashboard creates data drift and sync nightmares. | Strict read-only. If data is wrong, re-extract from PEP or fix the parser. |
| **FHIR / mCODE export** | Interesting for interoperability but premature. No consuming system expects FHIR from this tool yet. | Use CSV/Excel export for now. FHIR export can be a future milestone if MAVI integration needs it. |
| **Natural language search over clinical notes** | Evolucao and conduta are free-text, but building semantic search (embeddings, vector DB) is a separate project. | Simple substring search on text fields is sufficient for 901 patients. |
| **PDF viewer embedded in dashboard** | Streamlit cannot natively render PDFs inline. Workarounds (iframe, base64) are fragile and slow. | Keep the existing download button. Doctor opens PDF in their system viewer. |

## Feature Dependencies

```
Clinical detail view ──> Patient table with clinical columns (need the join logic first)
                    ──> Enriched export (same join)

CID distribution chart ──> Clinical filters: CID (filter drives chart, chart drives filter)

Staging distribution by CID ──> CID distribution (extends it)
                            ──> Requires staging normalization (parse TNM into stage groups)

Alertas / flags ──> ECOG distribution (needs ECOG parsing validated)
               ──> Data completeness dashboard (identifies missing data)

Clinical filters (ECOG, staging, Gleason) ──> Patient table with clinical columns (filters operate on joined data)

Gleason distribution ──> CID filter set to C61 (contextual chart)
```

## MVP Recommendation

**Phase 1: Surface the data (table stakes)**

Prioritize in this order:

1. **Patient table with clinical columns** -- the JOIN between patients and clinical_data is the foundation everything else builds on. Without this, no other feature works.
2. **Clinical detail view per patient** -- structured display of all 30+ fields for the selected patient. This is the core value proposition.
3. **Clinical metrics cards** -- extend the top metrics row with clinical data counts (with CID, with ECOG, parse success rate).
4. **CID distribution chart** -- first analytics view. Simple, high impact.
5. **Clinical filters: CID and convenio** -- basic filtering on the two most common queries.
6. **Enriched export** -- CSV/Excel with all clinical fields included.
7. **ECOG distribution** -- second analytics chart, clinically important.

**Phase 2: Clinical intelligence (differentiators)**

Defer to second iteration:

- Staging distribution by CID (requires staging normalization logic)
- Advanced filters (ECOG range, Gleason, medicamento text search)
- Data completeness dashboard
- Alertas / flags
- Gleason distribution (niche, prostate-only)
- BMI / vitals overview

**Rationale:** Phase 1 makes the existing parsed data visible and usable. Phase 2 adds analytical depth. The dependency chain means the JOIN logic and detail view must come first -- everything else layers on top.

## Sources

- mCODE (Minimal Common Oncology Data Elements) standard: https://www.hl7.org/fhir/us/mcode/ -- informed which clinical data elements are considered standard in oncology
- Flatiron OncoEMR feature set: https://flatiron.com/oncology/oncology-ehr -- reference for oncology-specific EMR capabilities
- mCODE initiative (ASCO): https://www.asco.org/news-initiatives/current-initiatives/cancer-care-initiatives/mcode-standard-data-ehr -- standard oncology data elements
- Integrated oncology operational dashboard (JCO): https://ascopubs.org/doi/10.1200/OP.2023.19.11_suppl.588 -- dashboard feature patterns
- Streamlit healthcare best practices: https://blog.streamlit.io/improving-healthcare-management-with-streamlit/
- Existing codebase analysis: `core/pdf_parser.py` (ClinicalData model with 30+ fields), `core/database.py` (ClinicalDataDB schema), `dashboard/app.py` (current dashboard showing only patient contact data)
