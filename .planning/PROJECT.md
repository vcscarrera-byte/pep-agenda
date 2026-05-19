# PEP Pacientes — Dashboard Clínico

## What This Is

Ferramenta para oncologistas que extrai dados de pacientes do PEP Oncologia D'Or (Tasy) via web scraping, parseia PDFs de consulta, e apresenta tudo em um dashboard Streamlit multipage. O scraper e parser são funcionais (901 pacientes, 851 PDFs extraídos). Phases 1-3 concluídas: data layer, navegação multipage, lista enriquecida com dados clínicos, filtros no sidebar, página de detalhe clínico, e analytics com 5 gráficos Plotly interativos (CID, ECOG, estadiamento, Gleason, convênio).

## Core Value

O oncologista deve conseguir visualizar, buscar e analisar os dados clínicos dos seus pacientes (CID, estadiamento, Gleason, ECOG, medicamentos, exames) de forma rápida e completa, diretamente no dashboard.

## Requirements

### Validated

- ✓ Scraper extrai lista de pacientes do PEP D'Or via Playwright — existing
- ✓ Download automático de PDFs de consulta — existing
- ✓ Parser extrai 30+ campos clínicos dos PDFs (CID, estadiamento, Gleason, ECOG, medicamentos, etc.) — existing
- ✓ Persistência em SQLite via SQLAlchemy (patients + clinical_data) — existing
- ✓ Dashboard básico com métricas, filtros por nome e status — existing
- ✓ Exportação CSV/Excel dos dados básicos — existing
- ✓ CLI com Typer para orquestrar extração — existing
- ✓ Data layer com JOIN patients+clinical_data, @st.cache_data(ttl=300), UniqueConstraint — Phase 1
- ✓ Dashboard multipage via st.navigation (Lista, Detalhe, Analytics, Export) — Phase 1
- ✓ N amostral em todas as métricas + botão "Recarregar dados" — Phase 1
- ✓ Lista de pacientes enriquecida com colunas clínicas (CID, estadiamento, ECOG) — Phase 2
- ✓ Filtros clínicos no sidebar: CID, estadiamento, convênio — Phase 2
- ✓ Página de detalhe clínico completo por paciente — Phase 2
- ✓ Analytics: 5 gráficos Plotly interativos (CID, ECOG, estadiamento, Gleason, convênio) com N amostral — Phase 3
- ✓ Métricas populacionais: Total Pacientes, Com CID, Com Estadiamento, Com ECOG, Taxa de Parse — Phase 3

### Active

- [ ] Filtros clínicos: busca por medicamento
- [ ] Timeline de evolução temporal por paciente (múltiplas consultas)
- [ ] Exportação enriquecida com todos os dados clínicos
- [ ] Alertas e flags: ECOG alto, sem follow-up, dados incompletos

### Out of Scope

- Integração com MAVI (prontuário) — será milestone separado futuro
- Edição de dados clínicos pelo dashboard — é read-only, fonte é o PEP
- Deploy em servidor/cloud — uso local pelo médico
- Autenticação no dashboard — uso single-user local
- Scraping de novos pacientes neste milestone — foco é dashboard

## Context

- Projeto brownfield funcional: ~3.300 linhas Python, 31+ commits
- 901 pacientes no banco, 851 com PDF baixado e dados clínicos extraídos
- 50 pacientes sem PDF (modal "Motivo do Acesso" — pacientes de outro médico)
- Tabela `clinical_data` tem 30+ campos: CID, estadiamento, Gleason, ECOG, Karnofsky, peso, altura, IMC, PA, medicamentos, exames, evolução, conduta
- Dashboard multipage com 3 páginas: lista de pacientes, detalhe clínico, analytics
- Stack: Python 3.12, Streamlit, Plotly, SQLAlchemy, Playwright, Pydantic, pdfplumber
- Usuário é o próprio médico oncologista — precisa de UX prática e rápida
- Futuro: dados serão exportados para projeto MAVI (prontuário clínico)

## Constraints

- **Stack**: Streamlit — manter o framework atual, não migrar para outro
- **Data**: Read-only — dashboard não modifica dados, apenas visualiza
- **Ambiente**: macOS local com conda — sem necessidade de containerização
- **Compatibilidade**: Manter estrutura existente (config/, core/, dashboard/, scraper/) intacta

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Streamlit como framework de dashboard | Já em uso, rápido para prototipar, adequado para uso single-user | ✓ Good |
| SQLite como banco | Simples, local, suficiente para ~1000 pacientes | ✓ Good |
| Dados clínicos em tabela separada (clinical_data) | Separação de concerns, permite múltiplas consultas por paciente | ✓ Good |
| Dashboard read-only | Fonte de verdade é o PEP, não o dashboard | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-03-30 after Phase 3 completion*
