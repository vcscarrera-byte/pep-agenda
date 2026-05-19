# Requirements: PEP Pacientes — Dashboard Clínico

**Defined:** 2026-03-30
**Core Value:** O oncologista deve conseguir visualizar, buscar e analisar os dados clínicos dos seus pacientes de forma rápida e completa no dashboard.

## v1 Requirements

### Data Foundation

- [x] **DATA-01**: Dashboard carrega dados clínicos via JOIN entre patients e clinical_data, com cache TTL de 5 minutos
- [x] **DATA-02**: Registros duplicados em clinical_data são tratados (dedup por paciente_id + data_consulta)
- [x] **DATA-03**: Toda métrica e gráfico exibe N amostral (ex: "N=523/851") para transparência de completude

### Navigation

- [x] **NAV-01**: Dashboard usa st.navigation com páginas separadas (Lista, Detalhe, Analytics, Export)
- [x] **NAV-02**: Navegação lateral com agrupamento lógico (Pacientes, Análise, Dados)

### Patient List

- [x] **LIST-01**: Tabela de pacientes exibe colunas clínicas: CID, estadiamento, ECOG, convênio, data_consulta além de nome e contato
- [x] **LIST-02**: Tabela é ordenável por qualquer coluna
- [x] **LIST-03**: Clicar/selecionar paciente navega para detalhe clínico

### Clinical Detail

- [x] **DET-01**: Página de detalhe exibe todos os campos clínicos do paciente em layout estruturado (dois blocos: diagnóstico à esquerda, dados clínicos à direita)
- [x] **DET-02**: Campos longos (evolução, conduta, impressão) são exibidos em seções expansíveis
- [x] **DET-03**: Dados vitais (peso, altura, IMC, PA) e ECOG/Karnofsky visíveis sem scroll
- [x] **DET-04**: Medicamentos em uso e exames exibidos em formato legível
- [x] **DET-05**: Download do PDF da consulta disponível na página de detalhe

### Clinical Filters

- [x] **FILT-01**: Filtro por CID (multiselect) na sidebar
- [x] **FILT-02**: Filtro por convênio (multiselect) na sidebar
- [x] **FILT-03**: Filtro por ECOG (range slider ou multiselect)
- [x] **FILT-04**: Filtro por estadiamento (multiselect)
- [x] **FILT-05**: Busca textual por nome do paciente (já existe, manter)

### Analytics

- [x] **ANAL-01**: Gráfico de distribuição de CIDs (bar chart com Plotly)
- [x] **ANAL-02**: Gráfico de distribuição de ECOG (bar chart)
- [x] **ANAL-03**: Métricas clínicas no topo: total pacientes, com CID, com estadiamento, com ECOG, taxa de parse
- [x] **ANAL-04**: Distribuição de estadiamento por CID (grouped bar chart)
- [x] **ANAL-05**: Distribuição de Gleason (filtrado para CID C61 / próstata)
- [x] **ANAL-06**: Distribuição de convênios

### Alerts

- [x] **ALERT-01**: Flag visual para pacientes com ECOG >= 3
- [x] **ALERT-02**: Flag visual para pacientes com dados incompletos (parse parcial/falho)
- [x] **ALERT-03**: Contagem de alertas no painel de métricas

### Export

- [x] **EXP-01**: Exportação CSV com todos os campos clínicos (JOIN completo patients + clinical_data)
- [x] **EXP-02**: Exportação Excel com todos os campos clínicos
- [x] **EXP-03**: Exportação respeita filtros aplicados (exporta apenas dados filtrados)

## v2 Requirements

### Advanced Analytics

- **ADV-01**: Data completeness heatmap — visualização de campos preenchidos por paciente
- **ADV-02**: BMI/vitais overview — histogramas de peso, IMC, PA com flags nutricionais
- **ADV-03**: Cross-tab convênio x CID para planejamento administrativo

### Advanced Search

- **SRCH-01**: Busca textual em medicamentos_em_uso (fuzzy matching)
- **SRCH-02**: Busca global type-ahead (nome, CID, prontuário)

### Timeline

- **TIME-01**: Timeline de evolução temporal por paciente (requer múltiplas consultas extraídas)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Integração MAVI | Milestone separado futuro |
| Edição de dados clínicos | Dashboard é read-only, fonte é o PEP |
| Deploy cloud/servidor | Uso local single-user |
| Autenticação no dashboard | Sem necessidade para uso local |
| PDF viewer embutido | Streamlit não suporta nativamente |
| Análise preditiva/ML | Dados insuficientes (single-snapshot) |
| Export FHIR/mCODE | Sem sistema consumidor ainda |
| Checagem de interações medicamentosas | Fora do escopo — é dashboard, não prescrição |
| Scraping de novos pacientes | Foco deste milestone é dashboard |

## Traceability

| REQ | Phase | Status |
|-----|-------|--------|
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 1 | Complete |
| DATA-03 | Phase 1 | Complete |
| NAV-01 | Phase 1 | Complete |
| NAV-02 | Phase 1 | Complete |
| LIST-01 | Phase 2 | Complete |
| LIST-02 | Phase 2 | Complete |
| LIST-03 | Phase 2 | Complete |
| DET-01 | Phase 2 | Complete |
| DET-02 | Phase 2 | Complete |
| DET-03 | Phase 2 | Complete |
| DET-04 | Phase 2 | Complete |
| DET-05 | Phase 2 | Complete |
| FILT-01 | Phase 2 | Complete |
| FILT-02 | Phase 2 | Complete |
| FILT-03 | Phase 2 | Complete |
| FILT-04 | Phase 2 | Complete |
| FILT-05 | Phase 2 | Complete |
| ANAL-01 | Phase 3 | Complete |
| ANAL-02 | Phase 3 | Complete |
| ANAL-03 | Phase 3 | Complete |
| ANAL-04 | Phase 3 | Complete |
| ANAL-05 | Phase 3 | Complete |
| ANAL-06 | Phase 3 | Complete |
| ALERT-01 | Phase 4 | Complete |
| ALERT-02 | Phase 4 | Complete |
| ALERT-03 | Phase 4 | Complete |
| EXP-01 | Phase 4 | Complete |
| EXP-02 | Phase 4 | Complete |
| EXP-03 | Phase 4 | Complete |
