#!/usr/bin/env python3
"""Fetch Hong Kong's Statutory Minimum Wage rates from the Labour Department.

Usage:  python3 -I countries/hongkong/fetch/fetch_labour.py

The Statutory Minimum Wage (SMW, Minimum Wage Ordinance, Cap. 608) is one
hourly rate for every employee except live-in domestic workers and student
interns. It has no machine-readable series: the Labour Department states each
rate in the guides it publishes when the rate changes, as PDF. This fetcher
downloads those guides, checks each is a PDF, extracts its text with
`pdftotext` (poppler) and requires the sentence that states the rate and its
effective date. A rate whose sentence is not found is a failure, not a
guess.

Writes a review sidecar, never the curated file:

    data/people/minimum_wage_from_labour.csv

one row per calendar year, the rate in force from January to April and from
May to December: every change so far took effect on 1 May. Promote it to
data/people/minimum_wage.csv after reviewing the diff.
"""
from __future__ import annotations

import csv
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "people" / "minimum_wage_from_labour.csv"
LD = "https://www.labour.gov.hk"

#: (effective 1 May of year, HK$ per hour, guide URL, the sentence that must
#: appear in it). The 2019 guide's footnote is the Department's own record of
#: the 2013-2017 steps.
RATES = (
    (2011, 28.0, f"{LD}/eng/public/pdf/smw/SMW_Reference_Guidelines_2019_eng.pdf",
     r"initial SMW rate was \$28 per hour"),
    (2013, 30.0, f"{LD}/eng/public/pdf/smw/SMW_Reference_Guidelines_2019_eng.pdf",
     r"raised to \$30, \$32\.5 and \$34\.5 on 1 May 2013, 1 May 2015 and "
     r"1 May 2017"),
    (2015, 32.5, f"{LD}/eng/public/smw/SMW_Reference_Guidelines_2015.pdf",
     r"SMW rate is \$32\.5 per hour with effect from 1 May 2015"),
    (2017, 34.5, f"{LD}/eng/public/SMW_Reference_Guidelines_Eng_34_5.pdf",
     r"raised from \$32\.5 per hour to \$34\.5 per hour with effect from "
     r"1 May 2017"),
    (2019, 37.5, f"{LD}/eng/public/pdf/smw/SMW_Reference_Guidelines_2019_eng.pdf",
     r"raised from \$34\.5 per hour to \$37\.5 per hour with effect from "
     r"1 May 2019"),
    (2023, 40.0, f"{LD}/common/public/pdf/smw/Concise_Guide_2023_Eng.pdf",
     r"With effect from 1 May 2023, the SMW rate is raised from \$37\.5 to "
     r"\$40 per hour"),
    (2025, 42.1, f"{LD}/common/public/pdf/smw/Concise_Guide_2025_Eng.pdf",
     r"With effect from 1 May 2025, the SMW rate is raised from \$40 to "
     r"\$42\.1 per hour"),
    (2026, 43.1, f"{LD}/common/public/pdf/smw/Concise_Guide_2026_Eng.pdf",
     r"SMW rate of \$43\.1 per hour applies to any hour worked on or after "
     r"1 May 2026"),
)
FIRST, LAST = 2011, 2026


def text_of(url: str, cache: dict) -> str:
    if url in cache:
        return cache[url]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    if not body.startswith(b"%PDF"):
        sys.exit(f"{url}: not a PDF ({body[:80]!r})")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(body)
        f.flush()
        out = subprocess.run(["pdftotext", f.name, "-"], check=True,
                             capture_output=True).stdout
    cache[url] = re.sub(r"\s+", " ", out.decode("utf-8", "replace"))
    return cache[url]


def main() -> None:
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext (poppler-utils) is needed to read the guides")
    cache: dict[str, str] = {}
    steps: dict[int, float] = {}
    for year, rate, url, sentence in RATES:
        if not re.search(sentence, text_of(url, cache)):
            sys.exit(f"{url}: the {year} rate sentence was not found; "
                     "the guide changed and the rate needs a fresh review")
        steps[year] = rate
    rows = []
    for y in range(FIRST, LAST + 1):
        before = max((s for s in steps if s < y), default=None)
        jan_apr = steps[before] if before is not None else None
        may_dec = steps[max(s for s in steps if s <= y)]
        rows.append((y, jan_apr, may_dec))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write("# Labour Department, Statutory Minimum Wage (Cap. 608), HK$ "
                "per hour; every change took effect on 1 May; blank = no "
                f"statutory minimum yet; read from the SMW guides; fetched "
                f"{date.today()}\n")
        w = csv.writer(f)
        w.writerow(["year", "smw_hkd_per_hour_jan_apr",
                    "smw_hkd_per_hour_may_dec"])
        for y, a, b in rows:
            w.writerow([y, "" if a is None else f"{a:g}", f"{b:g}"])
    print(f"wrote {OUT.name}: {FIRST}–{LAST}, {len(steps)} rate changes")


if __name__ == "__main__":
    main()
