import logging

from datetime import datetime, timedelta
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

log = logging.getLogger(__name__)

"O pipeline corre no venv isolado da imagem, a partir de /opt/football"
RUN = "cd /opt/football && /opt/football-venv/bin/python -m"

EXTRACT_COMMAND = (
    RUN + " ingestion.extract --competition {{ params.competition }} "
    "{% if params.seasons == 'current' %}--only-current"
    "{% else %}--seasons {{ params.seasons }}{% endif %}"
)

def log_failure(context) -> None:
    "Regista as falhas"
    ti = context["task_instance"]
    log.error("Falhou: tarefa=%s dag=%s tentativa=%s", ti.task_id, ti.dag_id, ti.try_number)

default_args = {
    "owner": "football",
    "retries": 0,
    "execution_timeout": timedelta(minutes=10),
    "on_failure_callback": log_failure,
}

with DAG(
    dag_id="football_pipeline",
    description="Extrai, transforma, valida e carrega dados de futebol e recalcula as análises",
    schedule="0 6 * * *",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(hours=1),
    default_args=default_args,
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
    dag.doc_md = __doc__

    extract = BashOperator(
        task_id="extract",
        bash_command=EXTRACT_COMMAND,
        retries=2,
        retry_delay=timedelta(minutes=2),
        execution_timeout=timedelta(minutes=20),
    )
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
        retries=2,
        retry_delay=timedelta(minutes=1),
    )
    calculate_analytics = BashOperator(
        task_id="calculate_analytics",
        bash_command=RUN + " analytics.statistics compare --competition {{ params.competition }}",
    )

    extract >> transform >> validate >> load >> calculate_analytics