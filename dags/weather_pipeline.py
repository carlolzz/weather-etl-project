
from datetime import datetime, timedelta
from airflow.sdk import dag, task

from src.constants import PROJECT_ROOT
from src.extract import run_extract
from src.transform import run_transform
from src.quality import run_checks
from src.load import load_daily


SILVER_DB = PROJECT_ROOT / "data" / "silver" / "warehouse.duckdb"


@dag(
    dag_id="weather_pipeline",
    schedule="0 6 * * *",
    start_date=datetime(2025, 8, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=5)},
    tags=["weather", "etl"],
)
def weather_pipeline():

    @task 
    def extract() -> dict:
        return run_extract()

    @task
    def transform(stats: dict) -> dict:
        return run_transform(PROJECT_ROOT)

    @task
    def quality(stats: dict) -> dict:
        run_checks(SILVER_DB)
        return stats

    @task
    def load(stats: dict) -> dict:
        return load_daily(PROJECT_ROOT)

    load(quality(transform(extract())))


weather_pipeline()