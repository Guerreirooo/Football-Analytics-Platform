FROM apache/airflow:3.4.0

# Pastas do pipeline e do ambiente isolado
USER root
RUN mkdir -p /opt/football /opt/football-venv \
    && chown airflow:0 /opt/football /opt/football-venv \
    && chmod -R g+rwX /opt/football /opt/football-venv

USER airflow

# O pipeline corre num venv próprio
COPY --chown=airflow:0 requirements-pipeline.txt /tmp/requirements-pipeline.txt
RUN python -m venv /opt/football-venv \
    && /opt/football-venv/bin/pip install --no-cache-dir -r /tmp/requirements-pipeline.txt