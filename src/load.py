
import sqlite3
import pandas as pd
from pathlib import Path
import logging

def load(day):
    db_path = "gold/pipeline.db"
    file_path = Path("gold") / day / "summary.parquet"

    df = pd.read_parquet(file_path)

    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS sensor_daily (
            sensor TEXT,
            day TEXT,
            avg_temp REAL,
            max_pm25 REAL,
            hours_above_35 INTEGER,
            PRIMARY KEY (sensor, day)
        )
    """)

    for _, row in df.iterrows():
        conn.execute("""
            INSERT INTO sensor_daily
            (sensor, day, avg_temp, max_pm25, hours_above_35)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(sensor, day) DO UPDATE SET
                avg_temp = excluded.avg_temp,
                max_pm25 = excluded.max_pm25,
                hours_above_35 = excluded.hours_above_35
        """, (
            row["sensor"],
            row["day"],
            row["avg_temp"],
            row["max_pm25"],
            row["hours_above_35"]
        ))

    conn.commit()

    count = conn.execute(
        "SELECT COUNT(*) FROM sensor_daily"
    ).fetchone()[0]

    logging.info(f"Load completed. Gold row count: {count}")

    print("SQLite yükləmə tamamlandı!")
    print("Gold cədvəlində sətir sayı:", count)

    conn.close()

if __name__ == "__main__":
    load("2026-11-03")