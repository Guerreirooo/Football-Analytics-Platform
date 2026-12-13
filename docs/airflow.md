# Orquestração com Apache Airflow

Airflow 3.4.0 em Docker Compose (LocalExecutor), adaptado do `docker-compose.yaml` oficial.
O pipeline corre num venv isolado (`/opt/football-venv`) e o Airflow só orquestra: cada tarefa é um
`python -m ...` cujo código de saída (0 = sucesso, 1 = falha) decide o estado da tarefa.

## Arranque
```powershell
# .env: FERNET_KEY, AIRFLOW_JWT_SECRET e AIRFLOW_ADMIN_PASSWORD (ver .env.example)
docker compose --profile airflow build
docker compose --profile airflow up airflow-init
docker compose --profile airflow up -d
```
UI em http://localhost:8080 (utilizador `airflow`). Parar sem apagar dados: `docker compose --profile airflow down`.

Segredos (PowerShell):
```powershell
function New-Secret { $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b).Replace('+','-').Replace('/','_') }
New-Secret
```

## DAG `football_pipeline`
```mermaid
graph LR
    extract --> transform --> validate --> load --> calculate_analytics
```

| Tarefa | Comando | Entrada -> saída | Retentativas |
|---|---|---|---|
| extract | `ingestion.extract` | API -> `data/raw/` | 2 (a cada 2 min) |
| transform | `processing.transform` | `raw/` -> `data/processed/` (Parquet) | 0 |
| validate | `processing.validation` | `processed/` -> `data/validated/` + `data/quarantine/` | 0 |
| load | `database.load` | `validated/` -> PostgreSQL (upsert) | 2 (a cada 1 min) |
| calculate_analytics | `analytics.statistics compare` | recria as vistas e reconcilia com a API (épocas fechadas) | 0 |

- Agendamento: diário às 06:00 UTC, só a época em curso (4 pedidos). Sem recuperação de dias perdidos (`catchup=False`).
- Manual: *Trigger* com `competition` e `seasons` (`current` ou, p. ex., `2023 2024 2025 2026` para uma carga inicial).
- `max_active_runs=1`: as tarefas partilham ficheiros em `data/`.

## Falhas e reexecução
- Retentativas só em extract e load (falhas passageiras de rede, API ou BD). As etapas determinísticas falham logo.
- O validate é uma porta de qualidade: com registos rejeitados (por omissão, 0 tolerados) termina com código 1, e o load não corre.
  Os rejeitados ficam em `data/quarantine/*_rejected.csv`, com o motivo.
- Reexecutar: na UI, *Clear* na tarefa com *Downstream*. É seguro: cada etapa é idempotente (upsert na BD, ficheiros reescritos por inteiro).
- Os logs de cada tarefa estão na UI. Os logs do extract também em `logs/extract.log` (fora do Docker).

## Notas
- Épocas em curso não são reconciliadas com a API (os endpoints podem estar dessincronizados). Ver `docs/metrics.md`.
- O compose é de desenvolvimento local. A documentação oficial desaconselha-o em produção.