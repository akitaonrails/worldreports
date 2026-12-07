#!/usr/bin/env python3
"""Fetch the IMF's general-government net interest for the fiscal.interest slot.

Usage:  python3 -I countries/australia/fetch/fetch_imf_fiscal.py

The canonical fiscal.interest slot draws the GENERAL GOVERNMENT
(PLATE_SPINE.md "fiscal"). Neither the Fund nor the ABS publishes general-
government interest paid as a share of GDP for Australia back to 2006, so
the line is derived inside one IMF Fiscal Monitor vintage, as Brazil and
Israel derive theirs:

    net interest = primary net lending/borrowing − overall net lending/borrowing
                 = GGXONLB_G01_GDP_PT − GGXCNL_G01_GDP_PT   (% of GDP)

It is NET interest (interest paid minus interest received), not gross
interest paid. Australia's general government held more interest-earning
assets than it owed interest on in FY2005/06–FY2007/08, so those years are
negative: a net receipt, not a missing value.

DataMapper years for Australia are July–June fiscal years labelled by the
year they END (2025 = FY2024/25), the same convention as fiscal.csv: the
overall and primary balances here equal fiscal.csv's IMF FM SDMX columns
to the rounding. DataMapper serves the latest vintage only, with staff
projections to 2031; years after core/spine.py IMF_LAST_ACTUAL are
projections and are not written.

Writes a review sidecar, never the curated file:

    data/fiscal/net_interest_from_imf.csv

Promote it to data/fiscal/net_interest.csv after reviewing the diff.

Checks: JSON content type, both indicators present for AUS, coverage from
FIRST to IMF_LAST_ACTUAL, and known values of each input and of the result.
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

ISO3 = "AUS"
OUT = HERE.parent / "data" / "fiscal" / "net_interest_from_imf.csv"
FIRST = 2006
#: indicator -> (column, known (fiscal-year-end, value) read on 2026-12-07)
SERIES = {
    "GGXONLB_G01_GDP_PT": ("primary_balance_pct_gdp", (2025, -1.94)),
    "GGXCNL_G01_GDP_PT": ("overall_balance_pct_gdp", (2025, -2.89)),
}
#: known derived values: FY2024/25 net payer, FY2005/06 net receiver.
KNOWN_NET = {2025: 0.95, 2006: -0.30}
API = "https://www.imf.org/external/datamapper/api/v1/{code}/{iso}"


def series(code: str) -> dict[int, float]:
    req = urllib.request.Request(API.format(code=code, iso=ISO3),
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"DataMapper answered {ctype!r}, not JSON: {body[:200]!r}")
    vals = json.loads(body).get("values", {}).get(code, {}).get(ISO3)
    if not vals:
        sys.exit(f"DataMapper has no {code} for {ISO3}")
    out = {int(y): float(v) for y, v in vals.items()
           if v is not None and FIRST <= int(y) <= spine.IMF_LAST_ACTUAL}
    if sorted(out) != list(range(FIRST, spine.IMF_LAST_ACTUAL + 1)):
        sys.exit(f"DataMapper {code} covers {sorted(out)}, expected every "
                 f"year {FIRST}–{spine.IMF_LAST_ACTUAL}")
    return out


def main() -> None:
    data = {}
    for code, (col, (ky, kv)) in SERIES.items():
        data[col] = series(code)
        got = data[col].get(ky)
        if got is None or abs(got - kv) > 0.006:
            sys.exit(f"known value: {code} {ky} expected {kv}, IMF says {got}")
    pb, ob = data["primary_balance_pct_gdp"], data["overall_balance_pct_gdp"]
    net = {y: pb[y] - ob[y] for y in pb if y in ob}
    for y, kv in KNOWN_NET.items():
        if abs(net[y] - kv) > 0.006:
            sys.exit(f"known value: net interest {y} expected {kv}, "
                     f"derived {net[y]:.4f}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# IMF Fiscal Monitor via DataMapper ({spine.IMF_WEO} "
                f"vintage), {ISO3} general government, July-June fiscal years "
                f"labelled by the year they end; net interest = "
                f"GGXONLB_G01_GDP_PT - GGXCNL_G01_GDP_PT, % of GDP, from "
                f"unrounded inputs; projections after {spine.IMF_LAST_ACTUAL} "
                f"dropped; fetched {date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "primary_balance_pct_gdp",
                    "overall_balance_pct_gdp", "net_interest_pct_gdp"])
        for y in sorted(net):
            w.writerow([y, f"{pb[y]:.2f}", f"{ob[y]:.2f}", f"{net[y]:.2f}"])
    print(f"wrote {OUT.relative_to(ROOT)}: {min(net)}–{max(net)}")


if __name__ == "__main__":
    main()
