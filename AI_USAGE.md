# Süni intellekt istifadəsi

**Alət:** Claude (Anthropic) — söhbət interfeysi.

**Harada və necə istifadə etdim:**
- `src/` (extract, transform, load, pipeline, report), `dags/week4_2026201200.py`, `tests/` — ilk qaralama kodu Claude-un təklifi əsasında hazırlanıb, mən oxuyub başa düşdüm, öz API-mə (ID 2026201200) qarşı işə saldım və test etdim.
- `DECISIONS.md` və `README.md` — Claude-la birlikdə hazırlanıb, qərarların səbəblərini özüm yoxladım.
- Claude-un tapdığı səhv: `count_rows` funksiyasında `fetchone()` DuckDB nəticəsini açıq saxlayırdı; `fetchall()` ilə düzəldildi.

