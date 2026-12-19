
import json
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO
)

def transform(day):
    bronze_dir = Path("bronze") / day
    records = []

    for file in sorted(bronze_dir.glob("page_*.json")):
        with open(file, encoding="utf-8") as f:
            data = json.load(f)
            records.extend(data["items"])

    if not records:
        raise ValueError("Bronze məlumatları tapılmadı!")

    df = pd.DataFrame(records)

    df["ts"] = pd.to_datetime(df["ts"])
    df["temp_c"] = pd.to_numeric(df["temp_c"])
    df["pm25"] = pd.to_numeric(df["pm25"])
    df["day"] = df["ts"].dt.strftime("%Y-%m-%d")

    silver_dir = Path("silver") / day
    gold_dir = Path("gold") / day

    silver_dir.mkdir(parents=True, exist_ok=True)
    gold_dir.mkdir(parents=True, exist_ok=True)

    df.to_parquet(
        silver_dir / "readings.parquet",
        index=False
    )

    gold = df.groupby(["sensor", "day"]).agg(
        avg_temp=("temp_c", "mean"),
        max_pm25=("pm25", "max"),
        hours_above_35=("pm25", lambda x: (x > 35).sum())
    ).reset_index()

    gold["avg_temp"] = gold["avg_temp"].round(2)

    gold.to_parquet(
        gold_dir / "summary.parquet",
        index=False
    )

    logging.info(
        f"Transform completed: {len(df)} rows, {len(gold)} gold rows"
    )

    print("Silver və Gold məlumatları yaradıldı!")
    print(gold)

if __name__ == "__main__":
    transform("2026-11-03")