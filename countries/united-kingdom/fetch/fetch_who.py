#!/usr/bin/env python3
"""Fetch the WHO's suicide and road-death rates, the spine's common yardsticks.

Usage:  python3 -I countries/united-kingdom/fetch/fetch_who.py

The spine's security.suicide and security.road_deaths slots read one
publisher for every country (core/spine.py COMMON, PLATE_SPINE.md
"Common yardsticks"): the WHO Global Health Estimates on the Global
Health Observatory OData API, both sexes.

  MH_12   age-standardised suicide rate per 100,000 (WHO world standard
          population), so an older country is not read as a more suicidal
          one; a national crude rate is a different statistic.
  RS_198  estimated road traffic death rate per 100,000: registered deaths
          corrected by the WHO for incomplete registration and for the
          30-day police definition, so a register that misses crash deaths
          does not read as safe roads.

Writes a review sidecar, never the curated file:

    data/common/who_gho_from_who.csv

Promote it to data/common/who_gho.csv after reviewing the diff.

Checks: JSON content type, the expected fields, the one country asked
for, one both-sexes value per year per indicator, coverage from FIRST at
least to MIN_LAST, and a known value per indicator. A year the WHO does
not publish stays missing.
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ISO3 = "GBR"
OUT = HERE.parent / "data" / "common" / "who_gho_from_who.csv"
FIRST = 2006
MIN_LAST = 2023
#: indicator -> (column, known (year, value) read off the GHO on 2026-12-07)
SERIES = {
    "MH_12": ("suicide_age_std_per_100k", (2019, 8.8)),
    "RS_198": ("road_deaths_per_100k", (2019, 2.7)),
}
API = ("https://ghoapi.azureedge.net/api/{code}?$filter=SpatialDim%20eq%20"
       "'{iso}'%20and%20Dim1%20eq%20'SEX_BTSX'")
FIELDS = ("SpatialDim", "TimeDim", "Dim1", "NumericValue")


def series(code: str) -> dict[int, float]:
    req = urllib.request.Request(API.format(code=code, iso=ISO3),
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"GHO answered {ctype!r}, not JSON: {body[:200]!r}")
    rows = json.loads(body).get("value")
    if not rows:
        sys.exit(f"GHO returned no {code} rows for {ISO3}")
    out: dict[int, float] = {}
    for r in rows:
        miss = [f for f in FIELDS if f not in r]
        if miss:
            sys.exit(f"GHO {code} row lacks {miss}")
        if r["SpatialDim"] != ISO3 or r["Dim1"] != "SEX_BTSX":
            sys.exit(f"GHO {code} returned {r['SpatialDim']}/{r['Dim1']}")
        y = int(r["TimeDim"])
        if y in out:
            sys.exit(f"GHO {code} has two both-sexes values for {y}")
        if y >= FIRST and r["NumericValue"] is not None:
            out[y] = float(r["NumericValue"])
    if not out or max(out) < MIN_LAST or min(out) > FIRST:
        sys.exit(f"GHO {code} covers {min(out, default=None)}–"
                 f"{max(out, default=None)}, expected {FIRST}–{MIN_LAST}+")
    return out


def main() -> None:
    data = {}
    for code, (col, (ky, kv)) in SERIES.items():
        data[col] = series(code)
        got = data[col].get(ky)
        if got is None or abs(got - kv) > 0.05:
            sys.exit(f"known value: {code} {ky} expected {kv}, GHO says {got}")
    years = sorted(set().union(*data.values()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# WHO Global Health Observatory, {ISO3}, both sexes: MH_12 "
                f"age-standardised suicide rate, RS_198 estimated road "
                f"traffic death rate; per 100,000; fetched {date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", *data])
        for y in years:
            w.writerow([y, *("" if (v := s.get(y)) is None else f"{v:.1f}"
                             for s in data.values())])
    print(f"wrote {OUT.relative_to(HERE.parents[2])}: {years[0]}–{years[-1]}")


if __name__ == "__main__":
    main()
