"Verificar se o ambiente do pipeline funciona dentro do airflow"

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

WORKDIR = "/opt/football"
PY = "/opt/football-venv/bin/python"

with DAG(
    dag_id="check_environment",
    description="Verifica o Python do pipeline, os imports, a base de dados e os dados",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["diagnostic"],
) as dag:
    python_version = BashOperator(
        task_id="python_version",
        bash_command=f"{PY} --version",
    )
    imports = BashOperator(
        task_id="imports",
        bash_command=(
            f"cd {WORKDIR} && {PY} -c "
            "\"import pandas, sqlalchemy, psycopg, requests, pyarrow; print('imports ok')\""
        ),
    )
    database = BashOperator(
        task_id="database",
        bash_command=f"cd {WORKDIR} && {PY} -m database.connection",
    )
    data_dir = BashOperator(
        task_id="data_dir",
        bash_command=f"ls -la {WORKDIR}/data",
    )

    python_version >> imports >> database >> data_dir