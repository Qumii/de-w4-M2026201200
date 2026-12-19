"""LOAD: gold -> DuckDB, (sensor, day) açarı ilə UPSERT (idempotent)."""
from __future__ import annotations

import logging

import duckdb
import pandas as pd

from . import config

log = logging.getLogger("w4.load")

DDL = """
CREATE TABLE IF NOT EXISTS gold_daily (
    sensor           VARCHAR   NOT NULL,
    day              DATE      NOT NULL,
    city             VARCHAR,
    avg_temp_c       DOUBLE,
    max_pm25         DOUBLE,
    hours_pm25_gt35  INTEGER,
    loaded_at        TIMESTAMP,
    PRIMARY KEY (sensor, day)
)
"""

UPSERT = """
INSERT INTO gold_daily
SELECT sensor, CAST(day AS DATE), city, avg_temp_c, max_pm25, hours_pm25_gt35,
       CAST(now() AS TIMESTAMP)
FROM gold_df
ON CONFLICT (sensor, day) DO UPDATE SET
    city = excluded.city,
    avg_temp_c = excluded.avg_temp_c,
    max_pm25 = excluded.max_pm25,
    hours_pm25_gt35 = excluded.hours_pm25_gt35,
    loaded_at = excluded.loaded_at
"""


def connect() -> duckdb.DuckDBPyConnection:
    config.WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(config.WAREHOUSE))
    con.execute(DDL)
    return con


def count_rows(con=None) -> int:
    own = con is None
    con = con or connect()
    try:
        return con.execute("SELECT COUNT(*) FROM gold_daily").fetchall()[0][0]
    finally:
        if own:
            con.close()


def load_day(day: str) -> int:
    gold_df = pd.read_parquet(config.GOLD_DIR / day / "daily.parquet")
    con = connect()
    try:
        before = count_rows(con)
        con.register("gold_df", gold_df)
        con.execute(UPSERT)
        after = count_rows(con)
    finally:
        con.close()
    log.info("LOAD_DONE date=%s upserted=%d count_before=%d count_after=%d",
             day, len(gold_df), before, after)
    return after
