#!/usr/bin/env python3
"""Fetch the IMF's purchasing-power-parity series, the spine's common yardsticks.

Usage:  python3 -I countries/united-kingdom/fetch/fetch_imf_ppp.py

Two spine slots are converted at purchasing-power parity rather than at
the exchange rate (core/spine.py COMMON, PLATE_SPINE.md "Common
yardsticks"), both from the IMF World Economic Outlook on the DataMapper
API, the one publisher that covers every atlas country, Taiwan and
Venezuela included:

  PPPPC   GDP per person, current international dollars: the
          economy.gdp_per_person slot draws it as published.
  PPPEX   implied PPP conversion rate, national currency per
          international dollar: a country's statutory minimum wage in
          national currency is divided by it, year by year
          (core/spine.py to_ppp), for the people.minimum_wage slot.

DataMapper serves the latest WEO only, with staff projections to 2031.
Years after core/spine.py IMF_LAST_ACTUAL are projections and are not
written; the latest year kept can still be an IMF estimate.

Writes a review sidecar, never the curated file:

    data/common/imf_ppp_from_imf.csv

Promote it to data/common/imf_ppp.csv after reviewing the diff.

Checks: JSON content type, both indicators present for the country,
coverage from FIRST to IMF_LAST_ACTUAL, and a known value per indicator.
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

ISO3 = "GBR"
OUT = HERE.parent / "data" / "common" / "imf_ppp_from_imf.csv"
FIRST = 2006
#: indicator -> (column, number format, known (year, value) read on
#: 2026-12-07). The PPP rate keeps six significant digits: a currency that
#: was redenominated (Venezuela) has rates of 1e-6 in early years.
SERIES = {
    "PPPPC": ("gdp_per_person_ppp_intl", ".0f", (2019, 50729)),
    "PPPEX": ("ppp_lcu_per_intl", ".6g", (2019, 0.67)),
}
API = "https://www.imf.org/external/datamapper/api/v1/{code}/{iso}"


def series(code: str) -> dict[int, float]:
    req = urllib.request.Request(API.format(code=code, iso=ISO3),
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"DataMapper answered {ctype!r}, not JSON: {body[:200]!r}")
    # DataMapper ignores the country filter and returns every country.
    vals = json.loads(body).get("values", {}).get(code, {}).get(ISO3)
    if not vals:
        sys.exit(f"DataMapper has no {code} for {ISO3}")
    # DataMapper rounds to three decimals. A value under 0.1 then has
    # fewer than three significant digits (the bolivar's PPP rate is 0
    # before 2019 and 0.001 in 2019): too coarse to convert with, so it
    # is left missing rather than drawn ±50% wrong.
    out = {int(y): float(v) for y, v in vals.items()
           if v is not None and abs(v) >= 0.1
           and FIRST <= int(y) <= spine.IMF_LAST_ACTUAL}
    if not out or max(out) < spine.IMF_LAST_ACTUAL:
        sys.exit(f"DataMapper {code} covers {min(out, default=None)}–"
                 f"{max(out, default=None)}, expected {FIRST}–"
                 f"{spine.IMF_LAST_ACTUAL}")
    return out


def main() -> None:
    data, fmt = {}, {}
    for code, (col, dec, (ky, kv)) in SERIES.items():
        data[col], fmt[col] = series(code), dec
        got = data[col].get(ky)
        if got is None or abs(got - kv) > abs(kv) * 0.002:
            sys.exit(f"known value: {code} {ky} expected {kv}, IMF says {got}")
    years = sorted(set().union(*data.values()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# IMF {spine.IMF_WEO} via DataMapper, {ISO3}: PPPPC GDP "
                f"per person (current international $), PPPEX implied PPP "
                f"rate (national currency per international $); "
                f"projections after {spine.IMF_LAST_ACTUAL} dropped; "
                f"fetched {date.today()}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", *data])
        for y in years:
            w.writerow([y, *("" if (v := data[c].get(y)) is None
                             else f"{v:{fmt[c]}}" for c in data)])
    print(f"wrote {OUT.relative_to(ROOT)}: {years[0]}–{years[-1]}")


if __name__ == "__main__":
    main()
