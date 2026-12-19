[![CI](https://github.com/Guerreirooo/Football-Analytics-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Guerreirooo/Football-Analytics-Platform/actions/workflows/ci.yml)

# Football Analytics Platform

Plataforma de engenharia de dados que recolhe dados de futebol da API football-data.org, transforma-os e valida-os, guarda-os em PostgreSQL, calcula estatísticas em SQL e disponibiliza-as através de uma API REST e de um dashboard. Cobre a Premier League em 4 épocas (1 520 jogos, 27 equipas).

> **In English:** an end-to-end data engineering project. A Python ETL pipeline (extract, transform, validate, load) orchestrated by Apache Airflow ingests football-data.org, loads PostgreSQL with idempotent upserts and a data-quality gate, computes standings and metrics with SQL views, and serves them through a FastAPI REST API and a Streamlit dashboard. Dockerized, tested (unit and integration) and built by GitHub Actions.

![Dashboard: classificação e corrida pela liderança](docs/images/Dashboard1.png)

<p>
  <img src="docs/images/Dashboard2.png" alt="Dashboard: corrida pela classificação" width="49%">
  <img src="docs/images/Dashboard3.png" alt="Dashboard: comparação de equipas" width="49%">
</p>

## Arquitetura

```mermaid
flowchart LR
    SRC["football-data.org"] -->|"HTTP"| EXTRACT
    subgraph ETL["Pipeline ETL (Python)"]
        EXTRACT["extract"] --> TRANSFORM["transform"] --> VALIDATE["validate"] --> LOAD["load"] --> ANALYTICS["calculate_analytics"]
    end
    LOAD -->|"upsert idempotente"| PG[("PostgreSQL")]
    ANALYTICS --> PG
    PG --> FASTAPI["FastAPI"] --> DASHBOARD["Dashboard Streamlit"]
    AIRFLOW["Apache Airflow"] -.->|"orquestra"| ETL
```

Detalhes, diagrama de implantação e decisões de engenharia: [docs/architecture.md](docs/architecture.md).

## Tecnologias

| Área | Tecnologia |
|---|---|
| Linguagem | Python 3.11 |
| Ingestão | Requests (retentativas, limite de pedidos, timeouts) |
| Transformação | pandas, Parquet (pyarrow) |
| Base de dados | PostgreSQL 17, SQLAlchemy |
| Orquestração | Apache Airflow 3 |
| API | FastAPI, Pydantic, OpenAPI/Swagger |
| Dashboard | Streamlit |
| Testes | pytest (unitários e de integração) |
| Contentores e CI | Docker, Docker Compose, GitHub Actions |

## O que o projeto faz

- **Ingestão robusta:** cliente HTTP com limite de 10 pedidos por minuto, retentativas com recuo, tratamento de 429/5xx e guarda o JSON original (camada *raw*) para reprocessar sem gastar pedidos.
- **Qualidade de dados:** regras de validação (equipas existentes, golos coerentes com o vencedor, sem duplicados...). Os registos rejeitados vão para quarentena com o motivo, e uma validação falhada **impede o carregamento**.
- **Carga idempotente e atómica:** `INSERT ... ON CONFLICT DO UPDATE` numa só transação. Correr o pipeline N vezes não cria duplicados e atualiza o que mudou.
- **Analytics em SQL:** vitórias, empates, derrotas, pontos, golos, casa e fora, rankings e evolução da classificação (funções de janela), documentadas em [docs/metrics.md](docs/metrics.md).
- **Reconciliação:** a classificação calculada compara-se com a oficial da API (valores e posições) nas épocas fechadas.
- **Orquestração:** DAG do Airflow com 5 tarefas, retentativas só onde fazem sentido, limites de tempo, execução diária e reexecução segura ([docs/airflow.md](docs/airflow.md)).
- **API REST** com validação, paginação, formato único de erros e documentação OpenAPI.
- **Dashboard:** a corrida pela classificação jornada a jornada, tabela com emblemas, ataque e defesa, casa e fora, estatísticas e comparação de equipas.

| Airflow | API |
|---|---|
| ![DAG](docs/images/airflow-dag.png) | ![Swagger](docs/images/swagger.png) |

## Como correr (Docker)

Pré-requisitos: Docker Desktop (ou Docker Engine com Compose) e uma chave gratuita da football-data.org.

```powershell
git clone https://github.com/Guerreirooo/Football-Analytics-Platform.git
cd Football-Analytics-Platform
Copy-Item .env.example .env
```

Edita o `.env` e preenche pelo menos `FOOTBALL_DATA_API_KEY` e `POSTGRES_PASSWORD`. Depois:

```powershell
docker compose up -d --build                        # PostgreSQL + API + dashboard
docker compose --profile tools run --rm pipeline    # carga de dados (4 épocas, cerca de 2 minutos)
```

| Serviço | Endereço |
|---|---|
| Dashboard | http://127.0.0.1:8501 |
| API (Swagger) | http://127.0.0.1:8000/docs |

Airflow (opcional, precisa de `FERNET_KEY`, `AIRFLOW_JWT_SECRET` e `AIRFLOW_ADMIN_PASSWORD` no `.env`, ver [docs/airflow.md](docs/airflow.md)):

```powershell
docker compose --profile airflow up -d              # UI em http://localhost:8080
```

Mais comandos em [docs/docker.md](docs/docker.md).

## Desenvolvimento local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
docker compose up -d postgres                       # base de dados para os testes de integração

python -m pytest -m "not integration"
python -m pytest                                    # todos os testes
uvicorn api.main:app --reload                       # API (pára o contentor api antes)
python -m streamlit run dashboard/app.py            # dashboard (pip install -r dashboard/requirements.txt)
```

Os passos do pipeline também correm à mão, por esta ordem:

```powershell
python -m ingestion.extract --only-current
python -m processing.transform
python -m processing.validation
python -m database.load
python -m analytics.statistics compare
```

## API

| Endpoint | Descrição |
|---|---|
| `GET /competitions` | Competições e épocas (jogos terminados, época fechada ou em curso) |
| `GET /teams` | Equipas de uma época (pesquisa e paginação) |
| `GET /matches` | Jogos (filtros por equipa, estado e jornada, paginação) |
| `GET /standings` | Classificação calculada (`TOTAL`, `HOME` ou `AWAY`) |
| `GET /standings/evolution` | Pontos e posição jornada a jornada |
| `GET /teams/{id}/statistics` | Estatísticas de uma equipa (total, casa e fora) |
| `GET /health` | Estado da API e da base de dados |

Todos os erros têm o formato `{"error": {"code", "message", "details"}}`. Ver [docs/api.md](docs/api.md).

## Qualidade

- **Testes unitários** (cliente HTTP, extração, transformação, regras de validação, contratos dos passos e da API) e **de integração** contra um PostgreSQL real, numa base de dados de teste isolada, com resultados calculados à mão. Ver [docs/testing.md](docs/testing.md).
- **CI (GitHub Actions):** testes unitários, testes de integração com cobertura, testes do dashboard, build das imagens Docker e validação do Compose.

## Descobertas e limitações

- **Plano gratuito da API:** 10 pedidos por minuto, 12 competições e 3 épocas fechadas mais a atual na Premier League (a 2022/23 devolve 403). Não há xG, remates nem passes. As conclusões estão em [docs/api_findings.md](docs/api_findings.md).
- **Sem deduções de pontos:** a API não as aplica em épocas passadas (por exemplo, Everton e Nottingham Forest em 2023/24), e as classificações deste projeto medem o desempenho desportivo.
- **Época em curso:** os endpoints de jogos e de classificações podem estar desfasados, por isso a reconciliação só corre em épocas fechadas.
- **Jogadores:** os plantéis chegam no JSON, mas não estão modelados (fora do âmbito desta versão).
- **Escala:** pensado para uma só máquina (Airflow com `LocalExecutor`, Compose de desenvolvimento).
- **Dados:** pertencem à football-data.org e não estão neste repositório (`data/` está no `.gitignore`). Consulta os termos de utilização da API.

## Próximos passos

- Mais ligas e uma segunda fonte com métricas avançadas (xG).
- Modelos de previsão de resultados.
- Análise de jogadores, com o plantel já disponível no JSON.
- Cargas mais frequentes e deploy na cloud (Kubernetes).

## Estrutura

```text
football-analytics-platform/
├── ingestion/        cliente da API e extração para data/raw/
├── processing/       transformação e validação (pandas, Parquet)
├── database/         modelos SQLAlchemy, ligação e carga idempotente
├── analytics/        queries e vistas SQL das métricas
├── api/              FastAPI (rotas, esquemas, repositório, erros)
├── dashboard/        Streamlit (cliente da API, transformações, interface)
├── airflow/          DAGs e imagem do Airflow
├── tests/            unitários e de integração
├── docs/             arquitetura, modelo de dados, métricas, API, Airflow, Docker, testes
├── .github/workflows/ CI
├── scripts/          teste da API
├── .streamlit/       tema do dashboard
├── Dockerfile        imagem da aplicação (API e pipeline)
└── docker-compose.yml
```

## Documentação

[Arquitetura](docs/architecture.md) · [Modelo de dados](docs/data_model.md) · [Métricas](docs/metrics.md) · [API](docs/api.md) · [Airflow](docs/airflow.md) · [Docker](docs/docker.md) · [Testes](docs/testing.md) · [Descobertas sobre a API](docs/api_findings.md)