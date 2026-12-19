"""Pipeline giriş nöqtəsi (CLI) və Airflow üçün task funksiyaları.

Nümunələr:
  python -m src.pipeline --date 2026-11-03
  python -m src.pipeline --start 2026-11-01 --end 2026-11-07
  python -m src.pipeline --date 2026-11-03 --prove          # idempotentlik sübutu
  python -m src.pipeline --date 2026-11-03 --max-retries 2 --base-delay 0.5
"""
from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys

from . import config, extract, load, transform
from .logging_setup import setup_logging

log = logging.getLogger("w4.pipeline")


# ---- Airflow task funksiyaları (hər biri yalnız ds götürür, fayl sistemi vasitəsilə əlaqə) ----
def task_extract(ds: str) -> None:
    setup_logging(console=False)
    extract.extract_day(ds)


def task_transform(ds: str) -> None:
    setup_logging(console=False)
    transform.transform_day(ds)


def task_load(ds: str) -> None:
    setup_logging(console=False)
    load.load_day(ds)


# ---- CLI ----
def run_day(day: str, policy: extract.RetryPolicy | None = None) -> int:
    log.info("RUN_START date=%s", day)
    extract.extract_day(day, policy=policy)
    transform.transform_day(day)
    n = load.load_day(day)
    log.info("RUN_DONE date=%s gold_count=%d", day, n)
    return n


def daterange(start: str, end: str):
    d, e = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while d <= e:
        yield d.isoformat()
        d += dt.timedelta(days=1)


def prove_idempotency(day: str, policy) -> bool:
    print(f"\n=== İdempotentlik sübutu: {day} ===")
    print(f"Başlanğıc  COUNT(*) = {load.count_rows()}")
    counts = []
    for i in (1, 2):
        run_day(day, policy)
        counts.append(load.count_rows())
        print(f"İşə salma {i}: COUNT(*) = {counts[-1]}")
    ok = counts[0] == counts[1]
    print("NƏTİCƏ:", "DƏYİŞMƏDİ ✔ (idempotent)" if ok else "DƏYİŞDİ ✘")
    log.info("IDEMPOTENCY_CHECK date=%s count_run1=%d count_run2=%d ok=%s", day, counts[0], counts[1], ok)
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Həftə 4 pipeline")
    ap.add_argument("--date")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--prove", action="store_true", help="eyni günü iki dəfə işə sal, COUNT(*) göstər")
    ap.add_argument("--max-retries", type=int, default=config.MAX_RETRIES)
    ap.add_argument("--base-delay", type=float, default=config.BASE_DELAY)
    ap.add_argument("--max-delay", type=float, default=config.MAX_DELAY)
    a = ap.parse_args(argv)

    setup_logging(console=True)
    policy = extract.RetryPolicy(max_retries=a.max_retries, base_delay=a.base_delay, max_delay=a.max_delay)
    log.info("CONFIG max_retries=%d base_delay=%.2f max_delay=%.1f", policy.max_retries,
             policy.base_delay, policy.max_delay)

    if a.date and a.prove:
        return 0 if prove_idempotency(a.date, policy) else 1
    days = [a.date] if a.date else list(daterange(a.start, a.end)) if a.start and a.end else None
    if not days:
        ap.error("--date və ya --start/--end verin")
    for d in days:
        run_day(d, policy)
    return 0


if __name__ == "__main__":
    sys.exit(main())
