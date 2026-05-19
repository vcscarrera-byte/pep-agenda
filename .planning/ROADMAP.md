# Roadmap: PEP Pacientes — Dashboard Clinico

## Overview

Este roadmap transforma o dashboard de um visualizador de dados cadastrais em uma ferramenta clinica completa. A jornada comeca com a fundacao de dados (corrigir bugs criticos de cache e duplicatas, estabelecer navegacao multi-pagina), avanca para as views clinicas primarias (lista enriquecida + detalhe do paciente + filtros), depois analytics populacionais (distribuicoes de CID, ECOG, estadiamento, Gleason), e finaliza com alertas clinicos e exportacao enriquecida. Cada fase entrega capacidade verificavel independentemente.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Data Foundation + Navigation** - Data layer limpa, cacheada e normalizada com router multi-pagina
- [x] **Phase 2: Clinical Views + Filters** - Lista de pacientes enriquecida, detalhe clinico completo e filtros clinicos (completed 2026-03-30)
- [ ] **Phase 3: Analytics** - Graficos populacionais de CID, ECOG, estadiamento, Gleason e convenios
- [x] **Phase 4: Alerts + Export** - Flags clinicos automaticos e exportacao CSV/Excel com dados completos (completed 2026-03-30)

## Phase Details

### Phase 1: Data Foundation + Navigation
**Goal**: O dashboard acessa dados clinicos corretos, desduplicados e normalizados, com navegacao multi-pagina funcional
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-02, DATA-03, NAV-01, NAV-02
**Success Criteria** (what must be TRUE):
  1. Dashboard carrega dados de patients JOIN clinical_data e exibe contagem correta (sem duplicatas inflando numeros)
  2. Navegacao lateral com paginas separadas (Lista, Detalhe, Analytics, Export) funciona via st.navigation
  3. Toda metrica exibe N amostral (ex: "N=523/851") mostrando transparencia de completude
  4. Cache invalida automaticamente apos 5 minutos e botao "Recarregar dados" limpa cache manualmente
**Plans**: 2 plans

Plans:
- [x] 01-01-PLAN.md — Data foundation: UniqueConstraint on clinical_data + cached data_layer.py
- [x] 01-02-PLAN.md — Multipage navigation with st.navigation + N amostral metrics

### Phase 2: Clinical Views + Filters
**Goal**: O oncologista visualiza, navega e filtra seus pacientes com todos os dados clinicos extraidos dos PDFs
**Depends on**: Phase 1
**Requirements**: LIST-01, LIST-02, LIST-03, DET-01, DET-02, DET-03, DET-04, DET-05, FILT-01, FILT-02, FILT-03, FILT-04, FILT-05
**Success Criteria** (what must be TRUE):
  1. Tabela de pacientes mostra CID, estadiamento, ECOG, convenio e data_consulta, ordenavel por qualquer coluna
  2. Clicar em um paciente abre pagina de detalhe com layout estruturado (diagnostico a esquerda, dados clinicos a direita)
  3. Campos longos (evolucao, conduta) sao expansiveis; dados vitais e ECOG visiveis sem scroll
  4. Filtros na sidebar (CID, convenio, ECOG, estadiamento multiselect + busca por nome) filtram a lista em tempo real
  5. Download do PDF da consulta disponivel na pagina de detalhe do paciente
**Plans**: 2 plans
**UI hint**: yes

Plans:
- [x] 02-01-PLAN.md — Shared components (filters + helpers) and enriched patient list with row selection
- [x] 02-02-PLAN.md — Clinical detail page with structured layout, vitals, expanders, and PDF download

### Phase 3: Analytics
**Goal**: O oncologista analisa a distribuicao clinica do seu painel de pacientes com graficos interativos
**Depends on**: Phase 2
**Requirements**: ANAL-01, ANAL-02, ANAL-03, ANAL-04, ANAL-05, ANAL-06
**Success Criteria** (what must be TRUE):
  1. Pagina de analytics exibe metricas no topo: total pacientes, com CID, com estadiamento, com ECOG, taxa de parse
  2. Graficos de distribuicao de CID, ECOG, estadiamento por CID e convenios exibidos com Plotly interativo
  3. Distribuicao de Gleason aparece filtrada automaticamente para pacientes com CID C61 (prostata)
  4. Todos os graficos exibem N amostral e sao consistentes com os filtros aplicados
**Plans**: 2 plans
**UI hint**: yes

Plans:
- [x] 03-01-PLAN.md — Chart builder functions (charts.py) with all 5 Plotly charts + metrics row + plotly dependency
- [x] 03-02-PLAN.md — Analytics page wiring all charts with sidebar filters and visual verification

### Phase 4: Alerts + Export
**Goal**: O oncologista identifica rapidamente pacientes que precisam de atencao e exporta dados clinicos completos
**Depends on**: Phase 3
**Requirements**: ALERT-01, ALERT-02, ALERT-03, EXP-01, EXP-02, EXP-03
**Success Criteria** (what must be TRUE):
  1. Pacientes com ECOG >= 3 e dados incompletos tem flag visual na lista e no detalhe
  2. Painel de metricas exibe contagem de alertas ativos
  3. Exportacao CSV e Excel inclui todos os campos clinicos (JOIN completo patients + clinical_data)
  4. Exportacao respeita filtros aplicados — exporta apenas o subconjunto filtrado
**Plans**: TBD

Plans:
- [x] 04-01: TBD
- [ ] 04-02: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Foundation + Navigation | 2/2 | Complete |  |
| 2. Clinical Views + Filters | 2/2 | Complete   | 2026-03-30 |
| 3. Analytics | 1/2 | In Progress|  |
| 4. Alerts + Export | 1/1 | Complete   | 2026-03-30 |
