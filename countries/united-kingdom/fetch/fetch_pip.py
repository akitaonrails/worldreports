#!/usr/bin/env python3
"""Fetch poverty at the atlas's common line from the World Bank PIP.

Usage:  python3 -I countries/united-kingdom/fetch/fetch_pip.py

The spine's people.poverty slot is one absolute line for every country:
US$15 a day per person in 2021 PPP (core/spine.py POVERTY_LINE), with the
World Bank's US$8.30 upper-middle-income line beside it. PIP computes the
headcount at any line from the same survey microdata it publishes, so the
API is queried twice per country at a pinned release
(core/spine.py POVERTY_PIP_VERSION) and every survey year is kept.

Writes a review sidecar, never the curated file:

    data/social/poverty_pip_from_wb.csv

Promote it to data/social/poverty_pip.csv after reviewing the diff.

The same rows carry PIP's Gini index (x100), which the spine's people.gini
slot draws (core/spine.py COMMON): poverty and inequality read off one
survey, one release, one welfare basis.

Checks: JSON content type, the expected fields, one country, one
reporting level, at most one row per year, every year carrying both
lines, coverage from 2006 at least to MIN_LAST, and a known value.
PIP reports survey years only; a missing year stays missing.

United Kingdom: PIP reads the Family Resources Survey through the
Luxembourg Income Study (survey acronym FRS-LIS), income-based, national
coverage, one comparability spell from 1994 on (the FES-LIS years before
1994 are outside the plate window). PIP labels each FRS financial year by
a reporting year and its last UK survey is 2021; DWP's own HBAI runs
later. At these lines the UK headcount is a few per cent; DWP's relative
measures (60% of the median, before and after housing costs) are the
lens, never this slot.
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from core import spine  # noqa: E402

ISO3 = "GBR"
LEVEL = "national"
OUT = HERE.parent / "data" / "social" / "poverty_pip_from_wb.csv"
FIRST = 2006
MIN_LAST = 2021
#: (year, line, headcount %) read off PIP 20260922 on 2026-12-07.
KNOWN = (2021, spine.POVERTY_LINE, 2.0)
API = "https://api.worldbank.org/pip/v1/pip"
FIELDS = ("reporting_year", "reporting_level", "welfare_type", "headcount",
          "gini", "survey_comparability", "survey_acronym", "country_code")


def query(line: float) -> list[dict]:
    q = urllib.parse.urlencode({
        "country": ISO3, "year": "all", "povline": f"{line:.2f}",
        "ppp_version": "2021", "version": spine.POVERTY_PIP_VERSION,
        "format": "json"})
    req = urllib.request.Request(f"{API}?{q}",
                                 headers={"User-Agent": "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read()
    if "json" not in ctype:
        sys.exit(f"PIP answered {ctype!r}, not JSON: {body[:200]!r}")
    rows = json.loads(body)
    if not isinstance(rows, list) or not rows:
        sys.exit(f"PIP returned no rows for {ISO3} at {line}")
    for r in rows:
        miss = [f for f in FIELDS if f not in r]
        if miss:
            sys.exit(f"PIP row lacks {miss}")
        if r["country_code"] != ISO3:
            sys.exit(f"PIP returned {r['country_code']}, asked for {ISO3}")
    rows = [r for r in rows
            if r["reporting_level"] == LEVEL and r["reporting_year"] >= FIRST]
    years = [r["reporting_year"] for r in rows]
    if len(years) != len(set(years)):
        sys.exit(f"PIP has more than one {LEVEL} row for a year: {years}")
    return rows


def main() -> None:
    hi = {r["reporting_year"]: r for r in query(spine.POVERTY_LINE)}
    lo = {r["reporting_year"]: r for r in query(spine.POVERTY_LINE_UMIC)}
    if set(hi) != set(lo):
        sys.exit(f"the two lines cover different years: {sorted(set(hi) ^ set(lo))}")
    if not hi or max(hi) < MIN_LAST:
        sys.exit(f"PIP coverage ends {max(hi, default=None)}, expected {MIN_LAST}+")
    ky, kl, kv = KNOWN
    got = round(hi[ky]["headcount"] * 100, 1)
    if kl != spine.POVERTY_LINE or abs(got - kv) > 0.15:
        sys.exit(f"known value: {ky} at ${kl} expected {kv}%, PIP says {got}%")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# World Bank PIP {spine.POVERTY_PIP_VERSION}, {ISO3} "
                f"{LEVEL}, 2021 PPP, US$ a day per person; survey years only\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "below_15_pct", "below_830_pct", "gini",
                    "welfare_type",
                    "reporting_level", "survey_comparability",
                    "survey_acronym"])
        for y in sorted(hi):
            a, b = hi[y], lo[y]
            if a["welfare_type"] != b["welfare_type"] or \
                    a["survey_comparability"] != b["survey_comparability"] \
                    or a["gini"] != b["gini"]:
                sys.exit(f"{y}: the two queries disagree on the survey")
            w.writerow([y, f"{a['headcount'] * 100:.1f}",
                        f"{b['headcount'] * 100:.1f}",
                        "" if a["gini"] is None else f"{a['gini'] * 100:.1f}",
                        a["welfare_type"],
                        a["reporting_level"], a["survey_comparability"],
                        a["survey_acronym"]])
    print(f"wrote {OUT.relative_to(ROOT)}: {len(hi)} survey years "
          f"{min(hi)}–{max(hi)}")


if __name__ == "__main__":
    main()
