from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

"O pipeline corre no venv isolado da imagem, a partir de /opt/football"
RUN = "cd /opt/football && /opt/football-venv/bin/python -m"

EXTRACT_COMMAND = (
    RUN + " ingestion.extract --competition {{ params.competition }} "
    "{% if params.seasons == 'current' %}--only-current"
    "{% else %}--seasons {{ params.seasons }}{% endif %}"
)

with DAG(
    dag_id="football_pipeline",
    description="Extrai, transforma, valida e carrega dados de futebol e recalcula as análises",
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    params={
        "competition": Param(
            "PL", type="string", pattern="^[A-Z0-9]{2,10}$",
            description="Código da competição (ex.: PL)",
        ),
        "seasons": Param(
            "current", type="string", pattern="^(current|[0-9]{4}( [0-9]{4})*)$",
            description="'current' (só a época em curso) ou anos separados por espaço (ex.: 2024 2025)",
        ),
    },
    tags=["football", "etl"],
) as dag:
    extract = BashOperator(task_id="extract", bash_command=EXTRACT_COMMAND)
    transform = BashOperator(
        task_id="transform",
        bash_command=RUN + " processing.transform --competition {{ params.competition }}",
    )
    validate = BashOperator(
        task_id="validate",
        bash_command=RUN + " processing.validation --competition {{ params.competition }}",
    )
    load = BashOperator(
        task_id="load",
        bash_command=RUN + " database.load --competition {{ params.competition }}",
    )
    calculate_analytics = BashOperator(
        task_id="calculate_analytics",
        bash_command=RUN + " analytics.statistics compare --competition {{ params.competition }}",
    )

    extract >> transform >> validate >> load >> calculate_analytics