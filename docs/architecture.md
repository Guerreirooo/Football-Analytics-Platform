# Arquitetura

## Fluxo de dados

```mermaid
flowchart LR
    SRC["football-data.org<br/>plano gratuito"] -->|"HTTP + token<br/>10 pedidos/min"| EXTRACT

    subgraph ETL["Pipeline ETL (Python)"]
        EXTRACT["extract"] --> TRANSFORM["transform"] --> VALIDATE["validate"] --> LOAD["load"] --> ANALYTICS["calculate_analytics"]
    end

    EXTRACT -.-> RAW[("data/raw<br/>JSON original")]
    TRANSFORM -.-> PROCESSED[("data/processed<br/>Parquet")]
    VALIDATE -.-> VALIDATED[("data/validated<br/>Parquet")]
    VALIDATE -.->|"rejeitados"| QUARANTINE[("data/quarantine<br/>CSV")]
    LOAD -->|"upsert idempotente"| PG[("PostgreSQL")]
    ANALYTICS -->|"vistas SQL e<br/>reconciliação com a API"| PG
    PG --> FASTAPI["FastAPI<br/>REST + OpenAPI"]
    FASTAPI --> DASHBOARD["Dashboard<br/>Streamlit"]
    AIRFLOW["Apache Airflow<br/>DAG football_pipeline"] -.->|"orquestra"| ETL
```

| Etapa | Entrada -> saída | Falha quando |
|---|---|---|
| extract | API -> `data/raw/` (um JSON por pedido, com data e hora) | pedido falha depois das retentativas |
| transform | `raw/` -> `processed/` (5 tabelas em Parquet) | JSON com estrutura inesperada |
| validate | `processed/` -> `validated/` (ou quarentena) | há registos rejeitados (por omissão, 0 tolerados) |
| load | `validated/` -> PostgreSQL (transação única) | violação de chave estrangeira ou restrição |
| calculate_analytics | recria as vistas e compara com a classificação oficial | diferenças nas épocas fechadas |

## Implementação (Docker Compose)

```mermaid
flowchart TB
    USER(["Utilizador"])
    subgraph COMPOSE["docker compose up -d"]
        DASH["dashboard :8501"]
        API["api :8000"]
        DB[("postgres :5432")]
    end
    subgraph TOOLS["perfil tools"]
        PIPE["pipeline<br/>carga manual"]
    end
    subgraph AIRFLOW["perfil airflow"]
        UI["airflow-apiserver :8080"]
        SCH["scheduler + dag-processor"]
        ADB[("airflow-db")]
    end
    USER --> DASH
    USER --> API
    USER --> UI
    DASH -->|"HTTP"| API
    API --> DB
    PIPE --> DB
    SCH --> DB
    SCH --> ADB
    UI --> ADB
```

- `docker compose up -d`: PostgreSQL, API e dashboard.
- `docker compose --profile tools run --rm pipeline`: carga de dados sem Airflow.
- `docker compose --profile airflow up -d`: acrescenta o Airflow (LocalExecutor, base de dados própria).
- Todas as portas ficam publicadas só em `127.0.0.1`.

## Qualidade

```mermaid
flowchart LR
    PUSH["git push"] --> CI["GitHub Actions"]
    CI --> U["Testes unitários"]
    CI --> D["Build das imagens<br/>e validação do Compose"]
    CI --> I["Testes de integração<br/>PostgreSQL real + cobertura"]
    CI --> T["Testes do dashboard"]
```

## Modelo de dados

Ver [data_model.md](data_model.md).

## Decisões de engenharia

| Decisão | Porquê | Custo |
|---|---|---|
| Chaves primárias = ids da API | Carga idempotente com `INSERT ... ON CONFLICT DO UPDATE`, sem lógica de deduplicação | Acoplamento a esta fonte: uma segunda fonte pedirá uma coluna `source` ou uma tabela de mapeamento |
| Parquet entre etapas | Mantém os tipos (inteiros com nulos, datas com fuso) e permite reexecutar cada etapa isoladamente | Mais um formato e uma dependência (pyarrow) |
| Etapa `validate` como porta de qualidade | Dados rejeitados nunca chegam à base de dados e ficam em quarentena com o motivo | Um registo mau bloqueia a carga (afinável com `--max-rejected`) |
| Métricas em vistas SQL, não materializadas | Os números estão sempre atualizados e a lógica é verificável em SQL | Recalculam-se a cada leitura (irrelevante nesta escala) |
| Reconciliação só em épocas fechadas | O endpoint de classificações pode estar à frente do de jogos numa época em curso | Não valida a época atual |
| Classificação sem deduções de pontos | A API não aplica deduções em épocas passadas (ex.: Everton e Nottingham Forest em 2023/24) | As tabelas medem desempenho desportivo e não coincidem com a oficial nesses casos |
| `LocalExecutor` no Airflow | Uma só máquina: menos 3 contentores e menos RAM do que o Celery | Não escala para vários workers |
| Pipeline num venv isolado dentro do Airflow | Evita conflitos com as versões que o Airflow fixa | Imagem maior |
| Dashboard só fala com a API | Uma única fonte de verdade para as regras de negócio | Mais um salto HTTP |
| Timeout na ligação à base de dados | Sem ele, uma BD que não responde bloqueava a API e as tarefas em vez de falhar | Nenhum |