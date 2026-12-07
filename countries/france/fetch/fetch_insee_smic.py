#!/usr/bin/env python3
"""Fetch INSEE's annual-average gross hourly SMIC.

Usage:  python3 -I countries/france/fetch/fetch_insee_smic.py

The spine's people.minimum_wage slot is the statutory minimum a full-time
adult is paid over a year, divided by 12 (core/spine.py COMMON). The SMIC
is revalued at irregular dates (in July before 2010, three times in 2022,
on 1 November 2024), so the rate in force on one day of the year is not
the year's pay. INSEE publishes the year's average gross hourly SMIC
itself, in the workbook behind "Salaire minimum interprofessionnel de
croissance (Smic)", sheet "Figure 4" (Pouvoir d'achat du Smic), France
excluding Mayotte. That publisher figure is the series used; nothing is
day-weighted here. There is no statutory 13th month in France.

Writes a review sidecar, never the curated file:

    data/macro/smic_avg_from_insee.csv

Promote it to data/macro/smic_avg.csv after reviewing the diff.

Transport: www.insee.fr answered this file with intermittent HTTP 500s
on 2026-12-07 (about one request in three, any client), so the download
is retried a few times before giving up.

Checks: the zip signature of an xlsx (INSEE answers some failures with an
HTML page and HTTP 200), the sheet and its header, one value per year,
coverage FIRST..MIN_LAST, a known value, and a cross-check of every year
against the revaluation table on sheet "Figure 1" (each rate weighted by
the days it was in force), which must agree within a cent and a half.
"""
from __future__ import annotations

import csv
import io
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "macro" / "smic_avg_from_insee.csv"
URL = ("https://www.insee.fr/fr/statistiques/fichier/1375188/"
       "marc-salair-smic.xlsx")
PAGE = "https://www.insee.fr/fr/statistiques/1375188"
FIRST = 2006
MIN_LAST = 2025
#: (year, € an hour) read off the INSEE page on 2026-12-07
KNOWN = (2022, 10.85)
TOL = 0.015


def _schedule(ws) -> list[tuple[date, float]]:
    """(date in force, gross hourly €) for every revaluation, oldest first."""
    out = []
    for row in ws.iter_rows(values_only=True):
        if (len(row) > 3 and isinstance(row[0], int)
                and hasattr(row[2], "year")
                and isinstance(row[3], (int, float))):
            out.append((row[2].date(), float(row[3])))
    return sorted(out)


def _weighted(sched, year: int) -> float:
    """Day-weighted average of the rates in force during `year`."""
    start, end = date(year, 1, 1), date(year + 1, 1, 1)
    total = 0.0
    for i, (d, rate) in enumerate(sched):
        nxt = sched[i + 1][0] if i + 1 < len(sched) else end
        lo, hi = max(d, start), min(nxt, end)
        if hi > lo:
            total += rate * (hi - lo).days
    return total / (end - start).days


def _get(url: str, tries: int = 5) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise
            time.sleep(3 * (i + 1))
    raise AssertionError("unreachable")


def main() -> None:
    body = _get(URL)
    if body[:2] != b"PK":
        sys.exit(f"INSEE did not answer with an xlsx: {body[:200]!r}")
    wb = openpyxl.load_workbook(io.BytesIO(body), read_only=True,
                                data_only=True)
    if "Figure 4" not in wb.sheetnames or "Figure 1" not in wb.sheetnames:
        sys.exit(f"unexpected sheets: {wb.sheetnames}")
    rows = list(wb["Figure 4"].iter_rows(values_only=True))
    header = " ".join(str(c) for r in rows[:3] for c in r if c)
    if "Smic horaire brut en moyenne annuelle" not in header:
        sys.exit(f"Figure 4 header changed: {header[:200]!r}")
    data: dict[int, float] = {}
    for r in rows:
        if isinstance(r[0], int) and isinstance(r[1], (int, float)):
            if r[0] in data:
                sys.exit(f"two annual averages for {r[0]}")
            data[r[0]] = float(r[1])
    data = {y: v for y, v in data.items() if y >= FIRST}
    missing = [y for y in range(FIRST, MIN_LAST + 1) if y not in data]
    if missing:
        sys.exit(f"Figure 4 lacks {missing}")
    ky, kv = KNOWN
    if abs(data[ky] - kv) > 0.005:
        sys.exit(f"known value: {ky} expected {kv}, INSEE says {data[ky]}")
    sched = _schedule(wb["Figure 1"])
    for y, v in sorted(data.items()):
        w = _weighted(sched, y)
        if abs(w - v) > TOL:
            sys.exit(f"{y}: annual average {v} but the revaluation table "
                     f"gives {w:.3f}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# INSEE, Smic horaire brut en moyenne annuelle (euros), "
                f"France excluding Mayotte, workbook {URL} sheet Figure 4, "
                f"page {PAGE}; fetched {date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "hourly_avg_eur"])
        for y in sorted(data):
            w.writerow([y, f"{data[y]:.2f}"])
    print(f"wrote {OUT.name}: {min(data)}–{max(data)}")


if __name__ == "__main__":
    main()
