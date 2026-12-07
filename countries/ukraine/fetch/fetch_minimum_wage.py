#!/usr/bin/env python3
"""Check Ukraine's statutory minimum-wage schedule against Eurostat.

Usage:  python3 -I countries/ukraine/fetch/fetch_minimum_wage.py

The spine's people.minimum_wage slot is the statutory monthly minimum a
full-time adult is paid over a year, ÷ 12, at the IMF's PPP rate. In
Ukraine the rate is set in hryvnia by each year's Law on the State
Budget, often in several steps a year, and there is no statutory 13th
salary. The step-by-step schedule (effective date, UAH per month, law)
is the curated file data/people/minimum_wage_schedule.csv; the laws
themselves sit on zakon.rada.gov.ua, which answers 405 "Human
Verification" to automated access (checked 2026-12-07), so the schedule
was transcribed and this fetcher is its machine check.

Eurostat publishes the same statutory rate for Ukraine in national
currency twice a year, on 1 January and 1 July (earn_mw_cur, geo=UA,
currency=NAC). This writes those values to a review sidecar:

    data/people/minimum_wage_eurostat_from_es.csv

and fails unless every 1 January and 1 July value implied by the curated
schedule equals Eurostat's. Promote the sidecar to
data/people/minimum_wage_eurostat.csv after review. Steps that fall
between those dates (April, September, October, December) are not
checked by Eurostat and are recorded in DATA_NOTES.md.

Checks: JSON content type, the one geography and currency asked for,
coverage at least to MIN_LAST, a known value and the schedule match.
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "people"
SCHEDULE = DATA / "minimum_wage_schedule.csv"
OUT = DATA / "minimum_wage_eurostat_from_es.csv"
FIRST = 2006
MIN_LAST = 2026
#: (half-year, UAH per month) read off Eurostat on 2026-12-07
KNOWN = ("2024-S2", 8000.0)
API = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/"
       "data/earn_mw_cur?geo=UA&currency=NAC&format=JSON&lang=EN")


def schedule() -> list[tuple[tuple[int, int], float]]:
    with SCHEDULE.open(encoding="utf-8") as f:
        rows = [r for r in csv.reader(f) if r and not r[0].startswith("#")]
    out = []
    for d, v, _law in rows[1:]:
        out.append(((int(d[:4]), int(d[5:7])), float(v)))
    return sorted(out)


def in_force(sched, y: int, m: int) -> float | None:
    v = None
    for ym, rate in sched:
        if ym <= (y, m):
            v = rate
    return v


def main() -> None:
    req = urllib.request.Request(API, headers={"User-Agent":
                                               "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"Eurostat answered {ctype!r}, not JSON: {body[:200]!r}")
    d = json.loads(body)
    dims = d.get("dimension", {})
    if list(dims.get("geo", {}).get("category", {}).get("index", {})) != ["UA"] \
            or list(dims.get("currency", {}).get("category", {})
                    .get("index", {})) != ["NAC"]:
        sys.exit("Eurostat returned another geography or currency")
    inv = {i: t for t, i in dims["time"]["category"]["index"].items()}
    data = {inv[int(k)]: float(v) for k, v in d["value"].items()
            if int(inv[int(k)][:4]) >= FIRST}
    if not data or int(max(data)[:4]) < MIN_LAST:
        sys.exit(f"earn_mw_cur UA ends {max(data, default=None)}")
    if data.get(KNOWN[0]) != KNOWN[1]:
        sys.exit(f"known value: {KNOWN} but Eurostat says {data.get(KNOWN[0])}")
    sched = schedule()
    bad = []
    for half, v in sorted(data.items()):
        y, m = int(half[:4]), 1 if half.endswith("S1") else 7
        if in_force(sched, y, m) != v:
            bad.append((half, v, in_force(sched, y, m)))
    if bad:
        sys.exit(f"schedule disagrees with Eurostat (half, Eurostat, "
                 f"schedule): {bad}")
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# Eurostat earn_mw_cur, geo=UA, currency=NAC: statutory "
                f"monthly minimum wage in UAH on 1 January (S1) and 1 July "
                f"(S2); fetched {date.today()}\n")
        w = csv.writer(f)
        w.writerow(["half_year", "uah_per_month"])
        for half in sorted(data):
            w.writerow([half, f"{data[half]:.0f}"])
    print(f"wrote {OUT.name}: {min(data)}–{max(data)}; schedule matches "
          f"{len(data)} Eurostat values")


if __name__ == "__main__":
    main()
