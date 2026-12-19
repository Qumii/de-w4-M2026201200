"""Mərkəzi konfiqurasiya. Bütün parametrlər mühit dəyişəni ilə dəyişdirilə bilər
(şifahi müdafiədə retry parametrini tez dəyişmək üçün)."""
import os
from pathlib import Path

STUDENT_ID = 2026201200          # Tələbə ID: M2026201200
ROOT = Path(os.getenv("W4_ROOT", Path(__file__).resolve().parents[1]))

# --- API ---
API_URL = os.getenv("W4_API_URL", "http://localhost:8000/v1/readings")
PER_PAGE = int(os.getenv("W4_PER_PAGE", "20"))

# --- Retry siyasəti ---
MAX_RETRIES = int(os.getenv("W4_MAX_RETRIES", "6"))        # ilk cəhddən sonra əlavə cəhd sayı
BASE_DELAY = float(os.getenv("W4_BASE_DELAY", "1.0"))      # saniyə
MAX_DELAY = float(os.getenv("W4_MAX_DELAY", "30.0"))       # backoff tavanı
CONNECT_TIMEOUT = float(os.getenv("W4_CONNECT_TIMEOUT", "3.05"))
READ_TIMEOUT = float(os.getenv("W4_READ_TIMEOUT", "10"))

# --- Qovluqlar ---
DATA_DIR = ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"      # xam cavablar: bronze/<tarix>/page_<n>.json
SILVER_DIR = DATA_DIR / "silver"      # tiplənmiş Parquet: silver/<tarix>/readings.parquet
GOLD_DIR = DATA_DIR / "gold"          # aqreqat Parquet: gold/<tarix>/daily.parquet
WAREHOUSE = ROOT / "warehouse" / "week4.duckdb"
LOG_FILE = ROOT / "logs" / "pipeline.log"

PM25_LIMIT = 35.0
