FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependências primeiro: esta camada só é reconstruída quando o requirements.txt muda
COPY requirements.txt .
RUN pip install -r requirements.txt

# Código da aplicação (segredos, dados e testes ficam de fora: ver .dockerignore)
COPY ingestion/ ingestion/
COPY processing/ processing/
COPY database/ database/
COPY analytics/ analytics/
COPY api/ api/

# Utilizador sem privilégios. O pipeline escreve em /app/data e /app/logs
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data /app/logs \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]