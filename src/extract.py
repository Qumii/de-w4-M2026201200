"""EXTRACT: etibarsız API-dən bütün səhifələri etibarlı oxumaq.

- timeout: (connect, read)
- status koduna görə qərar: 200 -> qəbul; 429/5xx -> təkrar; digər 4xx -> dərhal xəta
- eksponensial backoff + jitter ("equal jitter")
- Retry-After başlığına hörmət
- səhifələmə generatoru: iter_pages()
- xam cavablar bronze/<tarix>/page_<n>.json
"""
from __future__ import annotations

import datetime as dt
import logging
import random
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable, Iterator

import requests

from . import config

log = logging.getLogger("w4.extract")

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class ExtractError(RuntimeError):
    """Təkrar cəhdlər bitdi və ya təkrarlanmayan xəta."""


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = config.MAX_RETRIES
    base_delay: float = config.BASE_DELAY
    max_delay: float = config.MAX_DELAY
    connect_timeout: float = config.CONNECT_TIMEOUT
    read_timeout: float = config.READ_TIMEOUT


def parse_retry_after(value: str | None) -> float | None:
    """Retry-After: saniyə (məs. '2') və ya HTTP tarixi ola bilər."""
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(value)
        return max(0.0, (when - dt.datetime.now(dt.timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return None


def backoff_delay(retry_no: int, policy: RetryPolicy, rng=random) -> float:
    """Eksponensial backoff + 'equal jitter'.
    cap = min(max_delay, base * 2**(retry_no-1)); gecikmə = cap/2 + U(0, cap/2).
    Beləliklə minimal gözləmə sıfıra düşmür, amma müştərilər sinxronlaşmır."""
    cap = min(policy.max_delay, policy.base_delay * 2 ** (retry_no - 1))
    return cap / 2 + rng.uniform(0, cap / 2)


def fetch_page(
    session: requests.Session,
    day: str,
    page: int,
    per_page: int = config.PER_PAGE,
    policy: RetryPolicy | None = None,
    sleep: Callable[[float], None] = time.sleep,
    rng=random,
) -> tuple[dict, str]:
    """Bir səhifəni retry ilə gətirir. (payload, xam_mətn) qaytarır."""
    policy = policy or RetryPolicy()
    params = {"date": day, "page": page, "per_page": per_page}
    total_attempts = policy.max_retries + 1

    for attempt in range(1, total_attempts + 1):
        t0 = time.monotonic()
        resp, error = None, None
        try:
            resp = session.get(
                config.API_URL, params=params,
                timeout=(policy.connect_timeout, policy.read_timeout),
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            error = type(exc).__name__
        elapsed = time.monotonic() - t0

        status = resp.status_code if resp is not None else "ERR"
        log.info("REQ date=%s page=%d attempt=%d status=%s elapsed=%.3f",
                 day, page, attempt, status, elapsed)

        reason, retry_after = None, None
        if resp is not None:
            if resp.status_code == 200:
                try:
                    return resp.json(), resp.text
                except ValueError:
                    reason = "bad_json"
            elif resp.status_code in RETRYABLE_STATUS:
                reason = str(resp.status_code)
                retry_after = parse_retry_after(resp.headers.get("Retry-After"))
            else:  # 404, 400 ... təkrar cəhd mənasızdır
                raise ExtractError(f"təkrarlanmayan status {resp.status_code}: date={day} page={page}")
        else:
            reason = error

        if attempt == total_attempts:
            log.error("GIVEUP date=%s page=%d attempts=%d reason=%s", day, page, attempt, reason)
            raise ExtractError(f"{total_attempts} cəhddən sonra uğursuz: date={day} page={page} reason={reason}")

        if retry_after is not None:
            wait = retry_after + rng.uniform(0, 1.0)   # serverin istədiyi + kiçik jitter
        else:
            wait = backoff_delay(attempt, policy, rng)
        log.warning("RETRY date=%s page=%d attempt=%d reason=%s wait=%.2f retry_after=%s",
                    day, page, attempt, reason, wait, retry_after)
        sleep(wait)

    raise AssertionError("çatılmamalıdır")


def iter_pages(
    day: str, session: requests.Session, per_page: int = config.PER_PAGE,
    policy: RetryPolicy | None = None, sleep: Callable[[float], None] = time.sleep,
) -> Iterator[tuple[int, dict, str]]:
    """Generator: səhifələri ardıcıl verir; boş və ya natamam səhifədə dayanır."""
    page = 1
    while True:
        payload, raw = fetch_page(session, day, page, per_page, policy, sleep)
        items = payload.get("items", [])
        if not items:
            return
        yield page, payload, raw
        if len(items) < per_page:      # son (natamam) səhifə
            return
        page += 1


def _atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def extract_day(
    day: str, policy: RetryPolicy | None = None,
    session: requests.Session | None = None,
    sleep: Callable[[float], None] = time.sleep,
    per_page: int = config.PER_PAGE,
) -> list[Path]:
    """Bir günün bütün səhifələrini bronze/<tarix>/page_<n>.json kimi saxlayır."""
    dt.date.fromisoformat(day)  # format yoxlaması
    out_dir = config.BRONZE_DIR / day
    out_dir.mkdir(parents=True, exist_ok=True)
    own_session = session is None
    session = session or requests.Session()
    written: list[Path] = []
    rows = 0
    log.info("EXTRACT_START date=%s", day)
    try:
        for page, payload, raw in iter_pages(day, session, per_page, policy, sleep):
            path = out_dir / f"page_{page}.json"
            _atomic_write(path, raw)
            written.append(path)
            rows += len(payload["items"])
    finally:
        if own_session:
            session.close()
    if not written:
        raise ExtractError(f"{day} üçün data yoxdur")
    for stale in out_dir.glob("page_*.json"):   # əvvəlki işə salmadan qalan artıq səhifələr
        if stale not in written:
            stale.unlink()
    log.info("EXTRACT_DONE date=%s pages=%d rows=%d", day, len(written), rows)
    return written
