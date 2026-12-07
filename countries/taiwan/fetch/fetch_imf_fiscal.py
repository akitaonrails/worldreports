#!/usr/bin/env python3
"""Fetch the IMF's general-government gross debt for the fiscal.debt slot.

Usage:  python3 -I countries/taiwan/fetch/fetch_imf_fiscal.py

The canonical fiscal.debt slot draws GENERAL-GOVERNMENT gross debt
(PLATE_SPINE.md "fiscal": Eurostat EDP / IMF GGXWDG_NGDP). The Ministry of
Finance publishes central-government debt (i0232, fiscal/debt_central.csv)
but no general-government stock; the IMF World Economic Outlook does carry
Taiwan Province of China and publishes GGXWDG_NGDP for it, calendar years.
The MOF central line stays on the panel as a labelled second perimeter.

DataMapper serves the latest WEO only, with staff projections to 2031.
Years after core/spine.py IMF_LAST_ACTUAL are projections and are not
written; the latest year kept can still be an IMF estimate.

Writes a review sidecar, never the curated file:

    data/fiscal/debt_gg_from_imf.csv

Promote it to data/fiscal/debt_gg.csv after reviewing the diff.

Checks: JSON content type, the indicator present for TWN, every year from
FIRST to IMF_LAST_ACTUAL, and known values.
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from core import spine  # noqa: E402

ISO3 = "TWN"
CODE = "GGXWDG_NGDP"
OUT = HERE.parent / "data" / "fiscal" / "debt_gg_from_imf.csv"
FIRST = 2006
#: known values read on 2026-12-07 (WEO October 2026): the 2012 peak and 2025.
KNOWN = {2012: 39.2, 2025: 23.6}
API = "https://www.imf.org/external/datamapper/api/v1/{code}/{iso}"


def series() -> dict[int, float]:
    req = urllib.request.Request(API.format(code=CODE, iso=ISO3),
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"DataMapper answered {ctype!r}, not JSON: {body[:200]!r}")
    vals = json.loads(body).get("values", {}).get(CODE, {}).get(ISO3)
    if not vals:
        sys.exit(f"DataMapper has no {CODE} for {ISO3}")
    out = {int(y): float(v) for y, v in vals.items()
           if v is not None and FIRST <= int(y) <= spine.IMF_LAST_ACTUAL}
    if sorted(out) != list(range(FIRST, spine.IMF_LAST_ACTUAL + 1)):
        sys.exit(f"DataMapper {CODE} covers {sorted(out)}, expected every "
                 f"year {FIRST}–{spine.IMF_LAST_ACTUAL}")
    return out


def main() -> None:
    debt = series()
    for y, kv in KNOWN.items():
        if abs(debt[y] - kv) > 0.051:
            sys.exit(f"known value: {CODE} {y} expected {kv}, IMF says "
                     f"{debt[y]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# IMF {spine.IMF_WEO} via DataMapper, {ISO3}: {CODE} "
                f"general-government gross debt, % of GDP, calendar years; "
                f"projections after {spine.IMF_LAST_ACTUAL} dropped; fetched "
                f"{date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "gg_gross_debt_pct_gdp"])
        for y in sorted(debt):
            w.writerow([y, f"{debt[y]:.1f}"])
    print(f"wrote {OUT.relative_to(ROOT)}: {min(debt)}–{max(debt)}")


if __name__ == "__main__":
    main()
