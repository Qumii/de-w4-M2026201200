# Qərar jurnalı — Həftə 4 (M2026201200, M656a)

## Qərar 1. Retry sayı və gecikmə
**Seçim:** `max_retries=6` (cəmi 7 cəhd), `base_delay=1s`, `max_delay=30s`, eksponensial backoff + "equal jitter":
`cap = min(30, 1·2^(n-1))`, `gecikmə = cap/2 + U(0, cap/2)`. 429 və 5xx təkrarlanır; digər 4xx (məs. 404) dərhal xəta verir.
`Retry-After` varsa, gözləmə = `Retry-After + U(0,1)` san (server istədiyindən tez gəlmirik, amma müştərilər sinxron da gəlmir).
**Niyə:** API-nin xəta ehtimalı ~15% (ID-mə görə). Ardıcıl 7 uğursuzluğun ehtimalı 0.15⁷ ≈ 0.00002, yəni 6 retry praktikada kifayətdir; ən uzun gözləmə ~30 san olduğundan pipeline sonsuz asılmır.
**Rədd edilənlər:**
- *Sabit gecikmə (məs. hər dəfə 2 san)* — çoxlu müştəri eyni anda təkrar göndərəndə server yenə sıxılır (thundering herd); backoff yükü yayır.
- *Full jitter (`U(0, cap)`)* — gecikmə 0-a yaxın ola bilər, bu da 503 zamanı demək olar ki, dərhal təkrar vurmaq deməkdir. Equal jitter minimum gözləməyi təmin edir.
- *Sonsuz retry* — API tam çöksə pipeline əbədi asılır; Airflow-da isə task retry-ı (2 dəfə, 30 san) əlavə təhlükəsizlik qatıdır.

## Qərar 2. İdempotentlik üsulu
**Seçim:** `gold_daily` cədvəlində `PRIMARY KEY (sensor, day)` və `INSERT ... ON CONFLICT (sensor, day) DO UPDATE` (DuckDB upsert).
Eyni gün neçə dəfə işə salınsa, `COUNT(*)` dəyişmir, yalnız dəyərlər və `loaded_at` yenilənir. Bronze/silver/gold fayllarının yolu tarixlə müəyyən olduğundan, təkrar işə salma həmin faylları üzərinə yazır (append deyil).
**Niyə:** Atomikdir, açar semantikası aydındır, iki run eyni anda gəlsə də dublikat yaranmaz, və mövcud digər günlərə toxunmur.
**Rədd edilənlər:**
- *`DELETE WHERE day=… ; INSERT`* — iki əmr arasında uğursuzluq olsa gün cədvəldən itir (transaksiya əlavə etmək lazım gəlir).
- *`TRUNCATE` + tam yenidən yükləmə* — backfill-də digər günləri də silir və lazımsız bahalıdır.
- *Sadə `INSERT`* — hər təkrar işə salmada dublikat yaradır (idempotent deyil).

## Qərar 3. Partisiyalama
**Seçim:** Hər qat gün üzrə partisiyalanır: `data/bronze/<tarix>/page_<n>.json`, `data/silver/<tarix>/readings.parquet`, `data/gold/<tarix>/daily.parquet`. Airflow-da bir DAG run = bir `ds` günü.
**Niyə:** Gün təbii iş vahididir (API `date=` parametri qəbul edir). Uğursuz günü təkbaşına yenidən işə salmaq, 7 günlük backfill etmək və yalnız bir günü yoxlamaq asandır.
**Rədd edilən:** *Bütün dövrü tək faylda saxlamaq* — bir günü yeniləmək üçün hamını yenidən yazmaq lazım olur, backfill paralelləşmir. *Sensor üzrə partisiya* — sensor sayı azdır (3), gün isə zaman oxunun təbii açarıdır.

## Qərar 4. Anbar: DuckDB
**Seçim:** DuckDB (tək fayl, quraşdırma yoxdur, `ON CONFLICT` dəstəkləyir, Parquet ilə yaxşı işləyir).
**Rədd edilən:** *PostgreSQL* — bu həcm üçün ayrıca server artıqdır. *SQLite* — işləyərdi, amma analitik sorğular və Parquet inteqrasiyası zəifdir.
**Nəticə:** DuckDB tək yazıcıdır, ona görə DAG-da `max_active_runs=1` qoyuldu (backfill run-ları ardıcıl gedir).

## Qərar 5. Airflow konfiqurasiyası
`schedule="@daily"`, `start_date=2026-11-01`, `end_date=2026-11-07`, `catchup=True`, task `retries=2, retry_delay=30s`. Task-lar arasında data XCom ilə deyil, tarixlə müəyyən olunan fayl yolları ilə ötürülür (böyük data XCom-a düşmür, hər task təkbaşına yenidən işə salına bilir).
