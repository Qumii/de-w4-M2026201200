
import requests
import json
import logging
import time
import random
from pathlib import Path
from datetime import date

# Tələbə məlumatları
SID = 2026201200
BASE_URL = "http://localhost:8000/v1/readings"

# Log sistemi
Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

MAX_RETRIES = 5
PER_PAGE = 20

def fetch_page(day, page):
    """API-dən bir səhifəni retry mexanizmi ilə alır."""

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                BASE_URL,
                params={
                    "date": day,
                    "page": page,
                    "per_page": PER_PAGE
                },
                timeout=10
            )

            logger.info(
                f"Request page={page}, status={response.status_code}"
            )

            if response.status_code == 429:
                wait = float(
                    response.headers.get("Retry-After", 2)
                )
                logger.warning("429 error: rate limit")
                if attempt == MAX_RETRIES:
                    break

            elif response.status_code == 503:
                wait = min(2 ** (attempt - 1), 30)
                logger.warning("503 error: service unavailable")
                if attempt == MAX_RETRIES:
                    break

            else:
                response.raise_for_status()
                return response.json()

            wait += random.uniform(0, 1)

            logger.info(
                f"Retry {attempt}, waiting {wait:.2f} seconds"
            )
            time.sleep(wait)

        except requests.RequestException as e:
            logger.error(f"Request error: {e}")

            if attempt == MAX_RETRIES:
                raise

            wait = min(2 ** (attempt - 1), 30)
            wait += random.uniform(0, 1)
            time.sleep(wait)

    raise RuntimeError(f"Page {page} alınmadı!")

def extract(day):
    """Bütün səhifələri generator vasitəsilə oxuyur."""

    output_dir = Path("bronze") / day
    output_dir.mkdir(parents=True, exist_ok=True)

    page = 1
    total = 0

    while True:
        data = fetch_page(day, page)
        items = data["items"]

        if not items:
            break

        file_path = output_dir / f"page_{page}.json"

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        total += len(items)

        logger.info(
            f"Saved page={page}, items={len(items)}"
        )

        yield items

        if len(items) < PER_PAGE:
            break

        page += 1

    logger.info(
        f"Extract completed: date={day}, total={total}"
    )

if __name__ == "__main__":
    selected_date = "2026-11-03"

    for batch in extract(selected_date):
        print(f"Alınan məlumat sayı: {len(batch)}")

    print("Extract prosesi tamamlandı!")