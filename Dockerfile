FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

WORKDIR /app

# Instala dependências Python (exceto streamlit e plotly — não usados no VPS)
COPY requirements.txt .
RUN pip install --no-cache-dir \
    playwright \
    pydantic>=2.0 \
    pydantic-settings>=2.0 \
    sqlalchemy>=2.0 \
    pandas>=2.0 \
    python-dateutil \
    rich \
    python-dotenv \
    requests \
    anthropic>=0.30

# Playwright já vem com Chromium na imagem base — apenas registra
RUN playwright install chromium

# Copia o projeto
COPY . .

# Cria diretórios de dados e logs
RUN mkdir -p data/pdfs data/browser_profile logs

# Container fica ativo; Ofelia executa o script diariamente via docker exec
CMD ["sleep", "infinity"]
