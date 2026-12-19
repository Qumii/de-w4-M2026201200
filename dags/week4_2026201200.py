"""Airflow DAG: week4_2026201200  (extract -> transform -> load)

Backfill: 2026-11-01 .. 2026-11-07 (7 run). Hər run öz `ds` gününü emal edir.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))          # `src` paketini tapmaq üçün

from airflow import DAG

try:                                     # Airflow 3.x
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:                      # Airflow 2.x
    from airflow.operators.python import PythonOperator

from src import pipeline

STUDENT_ID = 2026201200

default_args = {
    "owner": f"M{STUDENT_ID}",
    "retries": 2,                          # task səviyyəsində təkrar (kod daxilindəki HTTP retry-dan ayrıdır)
    "retry_delay": timedelta(seconds=30),
}

with DAG(
    dag_id=f"week4_{STUDENT_ID}",
    description="Etibarsız API -> bronze/silver/gold -> DuckDB upsert",
    start_date=datetime(2026, 11, 1, tzinfo=timezone.utc),
    end_date=datetime(2026, 11, 7, tzinfo=timezone.utc),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,                     # DuckDB tək yazıcıdır: run-lar ardıcıl getməlidir
    default_args=default_args,
    tags=["week4", "data-engineering", f"M{STUDENT_ID}"],
) as dag:
    extract = PythonOperator(task_id="extract", python_callable=pipeline.task_extract,
                             op_kwargs={"ds": "{{ ds }}"})
    transform = PythonOperator(task_id="transform", python_callable=pipeline.task_transform,
                               op_kwargs={"ds": "{{ ds }}"})
    load = PythonOperator(task_id="load", python_callable=pipeline.task_load,
                          op_kwargs={"ds": "{{ ds }}"})

    extract >> transform >> load
