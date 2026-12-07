#!/usr/bin/env python3
"""Re-derive the atlas's common poverty line from INDEC and PIP.

Usage:  python3 -I countries/argentina/fetch/calibrate_pip_line.py

The spine's people.poverty line (core/spine.py POVERTY_LINE) is "Argentina's
line in international dollars". INDEC publishes the share of people in
households below the Canasta Básica Total, per adult equivalent, from the
EPH. The World Bank's PIP reads the same EPH microdata per person in 2021
PPP. For each year INDEC published both halves, this finds by bisection
the PIP line at which PIP's urban headcount equals INDEC's annual average
(the mean of the two halves in data/social/poverty.csv), i.e. the per-person
2021-PPP line that reproduces INDEC's rate on PIP's distribution.

Writes the review sidecar data/social/pip_line_calibration_check.csv;
the committed evidence is data/social/pip_line_calibration.csv. The atlas
line is the median of 2016–2023, rounded to the dollar. 2024 is kept in the
file but out of the median: INDEC's first half of 2024 (52.9%) follows the
December 2023 devaluation, and PIP's annual CPI deflation of a year with
~220% inflation does not line up with a semester basket, so the implied
line jumps to ~US$17.5.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from core import spine  # noqa: E402

DATA = HERE.parent / "data" / "social"
OUT = DATA / "pip_line_calibration_check.csv"
YEARS = range(2016, 2025)
MEDIAN_YEARS = range(2016, 2024)
API = "https://api.worldbank.org/pip/v1/pip"


def headcount(year: int, line: float) -> float:
    q = urllib.parse.urlencode({
        "country": "ARG", "year": year, "povline": f"{line:.4f}",
        "ppp_version": "2021", "version": spine.POVERTY_PIP_VERSION,
        "format": "json"})
    req = urllib.request.Request(f"{API}?{q}",
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        if "json" not in r.headers.get("Content-Type", ""):
            sys.exit("PIP did not answer JSON")
        rows = [x for x in json.load(r) if x["reporting_level"] == "urban"]
    if len(rows) != 1:
        sys.exit(f"{year}: expected one urban row, got {len(rows)}")
    return rows[0]["headcount"] * 100


def main() -> None:
    indec = {}
    with (DATA / "poverty.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(ln for ln in f if not ln.startswith("#")):
            if r["s1"] and r["s2"]:
                indec[int(r["year"])] = (float(r["s1"]) + float(r["s2"])) / 2
    out = []
    for y in YEARS:
        target = indec[y]
        lo, hi = 5.0, 40.0
        for _ in range(20):
            mid = (lo + hi) / 2
            if headcount(y, mid) < target:
                lo = mid
            else:
                hi = mid
        out.append((y, round(target, 2), round((lo + hi) / 2, 2)))
        print(y, out[-1][1:])
    med = statistics.median(v for y, _, v in out if y in MEDIAN_YEARS)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# INDEC annual poverty (mean of halves) vs the PIP line that "
                f"reproduces it, PIP {spine.POVERTY_PIP_VERSION}, ARG urban\n")
        f.write(f"# median 2016-2023 implied line: {med:.2f} US$/day 2021 PPP; "
                f"atlas line {spine.POVERTY_LINE}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "indec_poverty_pct", "implied_line_usd_ppp2021"])
        w.writerows(out)
    if round(med) != spine.POVERTY_LINE:
        sys.exit(f"median {med:.2f} no longer rounds to {spine.POVERTY_LINE}")
    print(f"median {med:.2f} → {spine.POVERTY_LINE}; wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
