"""REPORT.md-ni logs/pipeline.log-dan və gold cədvəlindən avtomatik yaradır.
İstifadə:  python -m src.report"""
from __future__ import annotations

import re
from collections import Counter

from . import config, load

REQ = re.compile(r"REQ date=(\S+) page=(\d+) attempt=(\d+) status=(\S+) elapsed=([\d.]+)")
RETRY = re.compile(r"RETRY date=(\S+) page=(\d+) attempt=(\d+) reason=(\S+) wait=([\d.]+)")
GIVEUP = re.compile(r"GIVEUP ")


def parse_log() -> dict:
    status, retries, longest, giveups = Counter(), 0, None, 0
    total_wait = 0.0
    for line in config.LOG_FILE.read_text(encoding="utf-8").splitlines():
        if m := REQ.search(line):
            status[m.group(4)] += 1
        elif m := RETRY.search(line):
            retries += 1
            w = float(m.group(5))
            total_wait += w
            if longest is None or w > longest[0]:
                longest = (w, m.group(1), m.group(2), m.group(3), m.group(4))
        elif GIVEUP.search(line):
            giveups += 1
    return {"status": status, "total": sum(status.values()), "retries": retries,
            "longest": longest, "giveups": giveups, "total_wait": total_wait}


def top_exceedance():
    con = load.connect()
    try:
        return con.execute("""
            SELECT sensor, day, city, hours_pm25_gt35, max_pm25, avg_temp_c
            FROM gold_daily ORDER BY hours_pm25_gt35 DESC, max_pm25 DESC, day, sensor LIMIT 5
        """).fetchall(), load.count_rows(con)
    finally:
        con.close()


def main() -> None:
    s = parse_log()
    top, n_rows = top_exceedance()
    st = s["status"]
    other = {k: v for k, v in st.items() if k not in ("200", "429", "503", "ERR")}
    lw = s["longest"]
    best = top[0]
    lines = [
        f"# Həftə 4 — Hesabat (Tələbə ID: M{config.STUDENT_ID}, Qrup: M656a)",
        "",
        "Bütün rəqəmlər `logs/pipeline.log` faylından götürülüb (`python -m src.report` ilə hesablanıb).",
        "Qeyd: log faylı bütün işə salmaları (backfill, idempotentlik yoxlaması və s.) ehtiva edir.",
        "",
        "## 1. API sorğuları (log: `REQ`, `RETRY` sətirləri)",
        "",
        "| Göstərici | Dəyər |",
        "|---|---|",
        f"| Cəmi HTTP sorğusu | {s['total']} |",
        f"| Uğurlu (200) | {st.get('200', 0)} |",
        f"| 429 (Too Many Requests) | {st.get('429', 0)} |",
        f"| 503 (Service Unavailable) | {st.get('503', 0)} |",
        f"| Timeout/bağlantı xətası | {st.get('ERR', 0)} |",
        f"| Digər status kodları | {other or 0} |",
        f"| Təkrar cəhd (RETRY) sayı | {s['retries']} |",
        f"| Tamamilə uğursuz (GIVEUP) | {s['giveups']} |",
        f"| Cəmi gözləmə vaxtı | {s['total_wait']:.1f} san |",
    ]
    if lw:
        lines.append(f"| Ən uzun gözləmə | {lw[0]:.2f} san (date={lw[1]}, page={lw[2]}, cəhd={lw[3]}, səbəb={lw[4]}) |")
    else:
        lines.append("| Ən uzun gözləmə | — (təkrar cəhd olmayıb) |")
    lines += [
        "",
        f"## 2. Gold cədvəli (`gold_daily`, cəmi {n_rows} sətir)",
        "",
        "PM2.5 > 35 olan saatların sayına görə ilk 5 (bərabərlikdə daha yüksək max PM2.5):",
        "",
        "| Sensor | Gün | Şəhər | PM2.5>35 saat | Max PM2.5 | Orta temp °C |",
        "|---|---|---|---|---|---|",
    ]
    for sensor, day, city, h, mx, t in top:
        lines.append(f"| {sensor} | {day} | {city} | {h} | {mx} | {t} |")
    lines += [
        "",
        f"**Nəticə:** PM2.5 həddini (35) ən çox aşan sensor və gün: **{best[0]}**, **{best[1]}** "
        f"({best[3]} saat, maksimum {best[4]}).",
        "",
        "## 3. Maraqlı məsləhətlər — nə öyrəndim",
        "",
        "<!-- DİQQƏT: aşağıdakı cümlələri YALNIZ həqiqətən sınadığınız alətlər üçün, öz sözlərinizlə yazın. -->",
        "- `curl -i` : TODO (öz cümlənizi yazın)",
        "- `jq` : TODO (öz cümlənizi yazın)",
        "",
    ]
    (config.ROOT / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print("REPORT.md yazıldı")


if __name__ == "__main__":
    main()
