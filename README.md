# de-w4-2026201200 — Etibarsız API-dən idempotent pipeline

Tələbə ID: **M2026201200** (kodda `2026201200`) · Qrup: M656a · Şəhər: Naxçıvan · Sensorlar: S16-1, S16-2, S16-3

```
API (429/503) → extract (retry, backoff+jitter) → bronze JSON
              → transform → silver Parquet → gold Parquet
              → load (DuckDB upsert, PK=(sensor, day)) → REPORT.md
```

## Quraşdırma
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## İşə salma
```bash
# Terminal 1: fərdi API (yalnız öz ID-nizlə!)
python mock_api_w4.py 2026201200

# Terminal 2:
python -m src.pipeline --date 2026-11-03                       # bir gün
python -m src.pipeline --start 2026-11-01 --end 2026-11-07     # 7 gün
python -m src.pipeline --date 2026-11-03 --prove               # idempotentlik sübutu (COUNT(*))
python -m src.report                                           # REPORT.md-ni logdan yaradır
pytest -q                                                      # testlər
```
Müdafiə üçün parametrləri dəyişmək: `--max-retries 2 --base-delay 0.5` və ya mühit dəyişənləri (`W4_MAX_RETRIES`, `W4_BASE_DELAY`, `W4_MAX_DELAY`).
API-nin xəta ehtimalını dəyişmək: `mock_api_w4.py`-də `FAIL = ...` sətri.

## Airflow
```bash
python -m venv .venv-af && source .venv-af/bin/activate
pip install "apache-airflow==3.*" requests pandas pyarrow duckdb      # və ya 2.x
export AIRFLOW_HOME=$PWD/airflow_home
export AIRFLOW__CORE__DAGS_FOLDER=$PWD/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow db migrate        # 2.x: airflow db init
airflow dags list | grep week4_2026201200

airflow dags test week4_2026201200 2026-11-03                     # bir run, UI-sız
# Backfill (7 run):
airflow dags backfill -s 2026-11-01 -e 2026-11-07 week4_2026201200               # Airflow 2.x
airflow backfill create --dag-id week4_2026201200 --from-date 2026-11-01 --to-date 2026-11-07   # Airflow 3.x
airflow standalone        # UI: qraf görünüşü, 7 uğurlu run, task logu
```
Mock API (port 8000) backfill zamanı işləməlidir.


Repo adı: **de-w4-M2026201200**. `.env` və sirlər yüklənmir.

## Təhvil çek-listi
- [ ] `logs/pipeline.log` SİZİN maşında, SİZİN ID ilə yaradılıb (bu qovluqda hazır log yoxdur, bu qəsdəndir)
- [ ] `python -m src.report` işlədildi, `REPORT.md`-də 3-cü bölmədə TODO-lar öz cümlələrinizlə əvəz olundu (ən azı 2 alət sınayın)
- [ ] `AI_USAGE.md`-də "Özüm etdiklərim" bölməsi dolduruldu
- [ ] Ekran görüntüləri `screenshots/`-də (aşağıya bax)
- [ ] GitHub linki növbəti dərsdən 1 gün əvvəl göndərildi

## Ekran görüntüləri (hər birində `whoami`, `date` və ID görünməlidir)
1. `whoami; date; python mock_api_w4.py 2026201200` — "şəhər=Naxçıvan sensor sayı=3" çıxışı
2. `curl -i "http://localhost:8000/v1/readings?date=2026-11-03"` (status/başlıqlar)
3. `python -m src.pipeline --date 2026-11-03 --prove` — COUNT(*) iki run-da eyni
4. Airflow: qraf görünüşü (DAG adı `week4_2026201200`), 7 uğurlu run, bir taskın logu
