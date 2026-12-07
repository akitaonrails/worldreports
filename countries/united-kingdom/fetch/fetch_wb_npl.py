#!/usr/bin/env python3
"""Fetch the IMF Financial Soundness non-performing-loan ratio, via the World Bank.

Usage:  python3 -I countries/united-kingdom/fetch/fetch_wb_npl.py

The spine's credit.npl slot reads one definition for every country
(core/spine.py COMMON, PLATE_SPINE.md "Common yardsticks"): the IMF
Financial Soundness Indicator "non-performing loans to total gross loans"
of deposit takers, compiled to the FSI Guide (90 days past due, or
unlikely to be repaid without the collateral). A central bank's own
ratio counts arrears its own way and is not substituted. The World Bank
redistributes the series as WDI FB.AST.NPER.ZS, annual; that API is the
route used here.

Writes a review sidecar, never the curated file:

    data/common/wb_npl_from_wb.csv

Promote it to data/common/wb_npl.csv after reviewing the diff.

Checks: JSON content type, the one country and indicator asked for, one
value per year, coverage at least to MIN_LAST, and a known value. A year
the IMF does not publish stays missing.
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
OUT = HERE.parent / "data" / "common" / "wb_npl_from_wb.csv"
FIRST = 2006
MIN_LAST = 2025
CODE = "FB.AST.NPER.ZS"
#: (year, % of gross loans) read off the WDI on 2026-12-07
KNOWN = (2019, 1.02)
API = (f"https://api.worldbank.org/v2/country/{ISO3}/indicator/{CODE}"
       f"?format=json&per_page=200&date={FIRST}:2100")


def main() -> None:
    req = urllib.request.Request(API, headers={"User-Agent":
                                               "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"WDI answered {ctype!r}, not JSON: {body[:200]!r}")
    page = json.loads(body)
    if not isinstance(page, list) or len(page) < 2 or not page[1]:
        sys.exit(f"WDI returned no {CODE} rows for {ISO3}: {page!r:.200}")
    data: dict[int, float] = {}
    for r in page[1]:
        if r["countryiso3code"] != ISO3 or r["indicator"]["id"] != CODE:
            sys.exit(f"WDI returned {r['countryiso3code']}/"
                     f"{r['indicator']['id']}")
        y = int(r["date"])
        if y in data:
            sys.exit(f"WDI has two {CODE} values for {y}")
        if r["value"] is not None:
            data[y] = float(r["value"])
    if not data or max(data) < MIN_LAST:
        sys.exit(f"{CODE} ends {max(data, default=None)}, expected {MIN_LAST}+")
    ky, kv = KNOWN
    if abs(data.get(ky, float("nan")) - kv) > 0.05:
        sys.exit(f"known value: {ky} expected {kv}, WDI says {data.get(ky)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# IMF Financial Soundness Indicators via World Bank WDI "
                f"{CODE}, {ISO3}: non-performing loans, % of total gross "
                f"loans, deposit takers, annual; fetched {date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "npl_pct_of_loans"])
        for y in sorted(data):
            w.writerow([y, f"{data[y]:.2f}"])
    print(f"wrote {OUT.name}: {min(data)}–{max(data)}")


if __name__ == "__main__":
    main()
