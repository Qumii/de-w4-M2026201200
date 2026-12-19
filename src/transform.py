"""TRANSFORM: bronze -> silver (Parquet, düzgün tiplər) -> gold (sensor/gün aqreqatı)."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import pandas as pd

from . import config

log = logging.getLogger("w4.transform")


def _page_no(p: Path) -> int:
    return int(re.search(r"page_(\d+)\.json$", p.name).group(1))


def build_silver(day: str) -> Path:
    files = sorted((config.BRONZE_DIR / day).glob("page_*.json"), key=_page_no)
    if not files:
        raise FileNotFoundError(f"bronze yoxdur: {day}")
    rows = []
    for f in files:
        rows.extend(json.loads(f.read_text(encoding="utf-8"))["items"])

    df = pd.DataFrame(rows)
    df = df.astype({"sensor": "string", "city": "string"})
    df["ts"] = pd.to_datetime(df["ts"], format="%Y-%m-%dT%H:%M:%S")
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="coerce").astype("float64")
    df["pm25"] = pd.to_numeric(df["pm25"], errors="coerce").astype("float64")

    n_raw = len(df)
    df = (df.drop_duplicates(["sensor", "ts"], keep="last")
            .sort_values(["sensor", "ts"]).reset_index(drop=True))
    nulls = int(df[["temp_c", "pm25"]].isna().sum().sum())
    out = config.SILVER_DIR / day / "readings.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    log.info("SILVER_DONE date=%s rows_raw=%d rows=%d duplicates_removed=%d nulls=%d sensors=%d",
             day, n_raw, len(df), n_raw - len(df), nulls, df["sensor"].nunique())
    return out


def build_gold(day: str) -> Path:
    df = pd.read_parquet(config.SILVER_DIR / day / "readings.parquet")
    df["day"] = df["ts"].dt.floor("D")
    gold = (df.groupby(["sensor", "day", "city"], as_index=False)
              .agg(avg_temp_c=("temp_c", "mean"),
                   max_pm25=("pm25", "max"),
                   hours_pm25_gt35=("pm25", lambda s: int((s > config.PM25_LIMIT).sum()))))
    gold["avg_temp_c"] = gold["avg_temp_c"].round(2)
    out = config.GOLD_DIR / day / "daily.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    gold.to_parquet(out, index=False)
    log.info("GOLD_DONE date=%s rows=%d", day, len(gold))
    return out


def transform_day(day: str) -> Path:
    build_silver(day)
    return build_gold(day)
