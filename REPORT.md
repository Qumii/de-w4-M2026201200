# Həftə 4 — Hesabat (Tələbə ID: M2026201200, Qrup: M656a)

Bütün rəqəmlər `logs/pipeline.log` faylından götürülüb (`python -m src.report` ilə hesablanıb).
Qeyd: log faylı bütün işə salmaları (backfill, idempotentlik yoxlaması və s.) ehtiva edir.

## 1. API sorğuları (log: `REQ`, `RETRY` sətirləri)

| Göstərici | Dəyər |
|---|---|
| Cəmi HTTP sorğusu | 46 |
| Uğurlu (200) | 40 |
| 429 (Too Many Requests) | 1 |
| 503 (Service Unavailable) | 5 |
| Timeout/bağlantı xətası | 0 |
| Digər status kodları | 0 |
| Təkrar cəhd (RETRY) sayı | 6 |
| Tamamilə uğursuz (GIVEUP) | 0 |
| Cəmi gözləmə vaxtı | 7.6 san |
| Ən uzun gözləmə | 2.88 san (date=2026-11-05, page=3, cəhd=3, səbəb=429) |

## 2. Gold cədvəli (`gold_daily`, cəmi 21 sətir)

PM2.5 > 35 olan saatların sayına görə ilk 5 (bərabərlikdə daha yüksək max PM2.5):

| Sensor | Gün | Şəhər | PM2.5>35 saat | Max PM2.5 | Orta temp °C |
|---|---|---|---|---|---|
| S16-1 | 2026-11-03 | Naxçıvan | 9 | 52.7 | 12.32 |
| S16-1 | 2026-11-05 | Naxçıvan | 9 | 51.5 | 9.72 |
| S16-3 | 2026-11-02 | Naxçıvan | 8 | 61.7 | 11.44 |
| S16-2 | 2026-11-03 | Naxçıvan | 8 | 55.3 | 11.95 |
| S16-2 | 2026-11-05 | Naxçıvan | 7 | 54.0 | 7.94 |

**Nəticə:** PM2.5 həddini (35) ən çox aşan sensor və gün: **S16-1**, **2026-11-03** (9 saat, maksimum 52.7).

## 3. Maraqlı məsləhətlər — nə öyrəndim

<!-- DİQQƏT: aşağıdakı cümlələri YALNIZ həqiqətən sınadığınız alətlər üçün, öz sözlərinizlə yazın. -->
- `curl -i` : TODO (öz cümlənizi yazın)
- `jq` : TODO (öz cümlənizi yazın)
