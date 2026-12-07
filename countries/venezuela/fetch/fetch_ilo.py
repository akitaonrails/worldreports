#!/usr/bin/env python3
"""Fetch ILOSTAT's Venezuelan monthly minimum wage, the cross-check for the
statutory minimum the people.minimum_wage slot converts at PPP.

Usage:  python3 -I countries/venezuela/fetch/fetch_ilo.py

The legal publisher of the minimum wage is the Gaceta Oficial (Imprenta
Nacional), whose host does not resolve in DNS from this network (EAI_AGAIN,
2026-10-25 and 2026-12-07). The curated people/minimum_wage.csv is therefore
transcribed from the decrees themselves (DATA_NOTES.md, "Common yardsticks")
and this fetcher pulls the one machine-readable official route that carries
the statutory level, so a refresh can be diffed against it:

  ILOSTAT EAR_INEE_NOC_NB_A, "Monthly minimum wage (local currency)",
  value as of 31 December, from the ILO's rplumber bulk API.

Only rows the ILO tags "Type of minimum wage: Singular national minimum
wage" (note I19:3444) are the statutory national rate. Earlier Venezuelan
rows (2018-2021) carry "Central tendency measure: Minimum" (T8:406) and
"full-time and part-time workers" (T12:145) instead: they are the lowest
wage observed, not the decree, and do not match the gazetted amounts. They
are written to the sidecar with their notes so the reviewer sees why they
are not used, and are never promoted.

Writes a review sidecar, never the curated file:

    data/people/minimum_wage_from_ilo.csv

Checks: the CSV signature (not HTML or a JSON error), the expected header, VEN rows only, one value per
year, the known value (2023: 130 bolívares, statutory) and at least the
2022-2024 statutory rows.
"""
from __future__ import annotations

import csv
import io
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ISO3 = "VEN"
OUT = HERE.parent / "data" / "people" / "minimum_wage_from_ilo.csv"
API = ("https://rplumber.ilo.org/data/indicator/?id=EAR_INEE_NOC_NB_A"
       f"&ref_area={ISO3}&format=.csv")
HEADER = ["ref_area", "source", "indicator", "time", "obs_value",
          "note_indicator", "note_source"]
STATUTORY = "I19:3444"        # Type of minimum wage: singular national
KNOWN = (2023, 130.0)         # GO 6.691 Ext., Decreto 4.653, from 15-03-2022
MUST_HAVE = (2022, 2023, 2024)


def main() -> None:
    req = urllib.request.Request(API, headers={"User-Agent":
                                               "worldreports-fetch"})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "")
        body = r.read().decode("utf-8-sig")
    # The API labels its CSV application/octet-stream, so the check is the
    # payload's own signature: an HTML error page or JSON error is refused.
    if "html" in ctype or not body.startswith('"ref_area"'):
        sys.exit(f"ILOSTAT answered {ctype!r}, not its CSV: {body[:200]!r}")
    rows = list(csv.DictReader(io.StringIO(body)))
    if not rows or list(rows[0]) != HEADER:
        sys.exit(f"ILOSTAT header changed: {list(rows[0]) if rows else None}")
    out: dict[int, tuple[float, str]] = {}
    for r in rows:
        if r["ref_area"] != ISO3 or r["indicator"] != "EAR_INEE_NOC_NB":
            sys.exit(f"unexpected row {r}")
        y = int(r["time"])
        if y in out:
            sys.exit(f"two ILOSTAT values for {y}")
        out[y] = (float(r["obs_value"]), r["note_indicator"])
    statutory = {y: v for y, (v, n) in out.items() if STATUTORY in n}
    missing = [y for y in MUST_HAVE if y not in statutory]
    if missing:
        sys.exit(f"no statutory (I19:3444) row for {missing}")
    ky, kv = KNOWN
    if statutory[ky] != kv:
        sys.exit(f"known value: {ky} expected {kv}, ILOSTAT says "
                 f"{statutory[ky]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# ILOSTAT EAR_INEE_NOC_NB_A, {ISO3}, monthly minimum wage "
                f"in the local currency of each year, as of 31 December; "
                f"statutory = note {STATUTORY} (singular national minimum "
                f"wage); fetched {date.today()}\n")
        w = csv.writer(f)
        w.writerow(["year", "min_wage_lcu_dec31", "statutory",
                    "note_indicator"])
        for y in sorted(out):
            v, n = out[y]
            w.writerow([y, f"{v:g}", int(STATUTORY in n), n])
    print(f"wrote {OUT.relative_to(HERE.parents[2])}: "
          f"{min(out)}–{max(out)}, statutory {sorted(statutory)}")


if __name__ == "__main__":
    main()
