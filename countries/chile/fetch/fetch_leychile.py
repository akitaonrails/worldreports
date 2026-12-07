#!/usr/bin/env python3
"""Chile's statutory minimum wage, checked against the statutes themselves.

Usage:  python3 -I countries/chile/fetch/fetch_leychile.py

The Ingreso Mínimo Mensual (IMM) is fixed by law, one reajuste law at a
time, and no official machine-readable series of it answered this network
(SOURCES.yaml). The laws do: the Biblioteca del Congreso Nacional serves
every statute as XML at

    https://www.leychile.cl/Consulta/obtxml?opt=7&idLey=<law number>

This script holds the schedule of the IMM for workers aged 18 to 65 (the
general rate, not the under-18/over-65 rate or the non-remunerational
one), each step citing the law that set it, downloads every cited law and
checks that the amount it is cited for is printed in that law's text. A
step whose amount the statute does not print (a formula or a conditional
trigger) carries its evidence in `basis` and is reported as such, never
as "found".

Outputs (sidecars; the curated files are promoted by hand):

  data/people/minimum_wage_levels_check.csv   the schedule + found flag
  data/people/minimum_wage_check.csv          the year's statutory pay

The year's pay is the sum of the twelve monthly levels in force on the
first of each month. Chile has no statutory 13th salary: the gratificación
legal (Código del Trabajo arts. 46-52) is a share of profits owed only by
firms that make them, and the Dirección del Trabajo rules that it cannot
be counted towards the minimum; private-sector aguinaldos are voluntary.
So the slot's monthly figure is the year's pay / 12.

The BCN answers bursts with an HTML "Not Allowed" page (HTTP 200 or 401)
or a JSON {"error": "Service limit has been reached"}; both are rejected
and retried after a pause, never cached.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = ROOT / "cache" / "leychile"
URL = "https://www.leychile.cl/Consulta/obtxml?opt=7&idLey={law}"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}

FIRST_YEAR, LAST_YEAR = 2006, 2025

# (in force from, CLP per month, law, basis). basis "statute" means the law
# prints the amount for the 18-65 rate from that date; anything else is the
# evidence for an amount the statute leaves to a formula or a condition.
LEVELS = [
    ("2005-07-01", 127_500, "20.039", "statute"),
    ("2006-07-01", 135_000, "20.039", "statute"),
    ("2007-07-01", 144_000, "20.204", "statute"),
    # 20.204 raised it to 145,000 from January 2008 only if GDP growth beat
    # 5.8%; 20.279 raises it "de $144.000", so the condition was not met.
    ("2008-07-01", 159_000, "20.279", "statute"),
    ("2009-07-01", 165_000, "20.359", "statute"),
    ("2010-07-01", 172_000, "20.449", "statute"),
    ("2011-07-01", 182_000, "20.524", "statute"),
    ("2012-07-01", 193_000, "20.614", "statute"),
    ("2013-08-01", 210_000, "20.689", "statute"),
    ("2014-07-01", 225_000, "20.763", "statute"),
    ("2015-07-01", 241_000, "20.763", "statute"),
    ("2016-01-01", 250_000, "20.763", "statute"),
    ("2016-07-01", 257_500, "20.935", "statute"),
    ("2017-01-01", 264_000, "20.935", "statute"),
    ("2017-07-01", 270_000, "20.935", "statute"),
    ("2018-01-01", 276_000, "20.935", "statute"),
    ("2018-09-01", 288_000, "21.112", "statute"),
    ("2019-03-01", 301_000, "21.112", "statute"),
    ("2020-03-01", 320_500, "21.112",
     "formula (21.112 art. 1, GDP projection); amount not printed in a "
     "statute: derived exactly from the OECD MW_CURP 2020 annual total "
     "(3,831,000) less the statutory levels either side"),
    ("2020-09-01", 326_500, "21.283", "statute"),
    ("2021-05-01", 337_000, "21.360", "statute"),
    ("2022-01-01", 350_000, "21.360",
     "condition (21.360 art. 7 b, IMACEC); confirmed by 21.456's subsidy "
     "band for the months before May 2022 ($349.000-$351.000)"),
    ("2022-05-01", 380_000, "21.456", "statute"),
    ("2022-08-01", 400_000, "21.456", "statute"),
    ("2023-01-01", 410_000, "21.456",
     "condition (21.456 art. 8, 12-month CPI to December 2022 above 7%) "
     "met; confirmed by 21.578's subsidy band ($409.000-$411.000)"),
    ("2023-05-01", 440_000, "21.578", "statute"),
    # 21.578 brought 470,000 forward to January 2024 only if CPI to
    # December 2023 exceeded 6%; its own subsidy band keeps 460,000 for
    # September 2023 to June 2024, so the condition was not met.
    ("2023-09-01", 460_000, "21.578", "statute"),
    ("2024-07-01", 500_000, "21.578", "statute"),
    ("2025-01-01", 510_636, "21.578",
     "CPI indexation (21.578, July-December 2024 CPI); amount from the "
     "Ministerio del Trabajo's bill announcement of 21.751 (\"de los "
     "actuales $510.636 a $529.000\")"),
    ("2025-05-01", 529_000, "21.751", "statute"),
    ("2026-01-01", 539_000, "21.751", "statute"),
    ("2026-05-01", 553_553, "21.830", "statute"),
]

# Known values: the OECD's annual totals (DSD_EARNINGS@MW_CURP, CLP, pay
# period A) for years where its month-count agrees with the statutes.
KNOWN = {2006: 1_575_000, 2016: 3_045_000, 2019: 3_586_000,
         2021: 4_002_000}


class FetchError(RuntimeError):
    pass


def law_text(law: str) -> str:
    """The statute's text, validated as BCN XML before it is cached."""
    number = law.replace(".", "")
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"ley_{number}.xml"
    if path.exists():
        raw = path.read_bytes()
    else:
        raw = b""
        for attempt in range(6):
            req = urllib.request.Request(URL.format(law=number),
                                         headers=HEADERS)
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    raw = r.read()
            except Exception as e:  # noqa: BLE001
                print(f"  ley {law} attempt {attempt + 1}: {e}",
                      file=sys.stderr)
                raw = b""
            if raw.startswith(b"<?xml") and b"<Norma" in raw[:600]:
                path.write_bytes(raw)
                break
            print(f"  ley {law} attempt {attempt + 1}: not XML "
                  f"({raw[:40]!r}), waiting", file=sys.stderr)
            raw = b""
            time.sleep(20 * (attempt + 1))
        if not raw:
            raise FetchError(f"ley {law}: no XML from {URL.format(law=number)}")
        time.sleep(5)
    text = raw.decode("utf-8", errors="replace")
    title = re.search(r"<TituloNorma>(.*?)</TituloNorma>", text, re.S)
    if not title or "INGRESO M" not in html.unescape(title.group(1)).upper():
        raise FetchError(f"ley {law}: not a minimum-wage statute")
    body = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", body)


def clp(v: int) -> str:
    return "$" + f"{v:,}".replace(",", ".")


def monthly(levels) -> dict[tuple[int, int], int]:
    """The level in force on the first of every month of the window."""
    steps = sorted((tuple(int(x) for x in d.split("-")[:2]), v)
                   for d, v, _, _ in levels)
    out = {}
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        for m in range(1, 13):
            now = [v for (sy, sm), v in steps if (sy, sm) <= (y, m)]
            if not now:
                raise FetchError(f"no level in force in {y}-{m:02d}")
            out[(y, m)] = now[-1]
    return out


def main() -> int:
    rows = []
    texts: dict[str, str] = {}
    for date, value, law, basis in LEVELS:
        if law not in texts:
            texts[law] = law_text(law)
        found = clp(value) in texts[law]
        if basis == "statute" and not found:
            raise FetchError(f"{date}: {clp(value)} not in ley {law}")
        rows.append((date, value, law, basis, "yes" if found else "no"))
        print(f"  {date} {clp(value):>9}  ley {law}  "
              f"{'printed' if found else 'evidence: ' + basis[:40]}")

    by_month = monthly(LEVELS)
    pay = {y: sum(by_month[(y, m)] for m in range(1, 13))
           for y in range(FIRST_YEAR, LAST_YEAR + 1)}
    for y, want in KNOWN.items():
        if pay[y] != want:
            raise FetchError(f"{y}: year's pay {pay[y]} != OECD {want}")
    print(f"  {len(KNOWN)} known annual totals agree with the OECD")

    out = DATA / "people"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "minimum_wage_levels_check.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "in_force_from", "clp_per_month", "law",
                    "basis", "amount_printed_in_law"])
        for date, value, law, basis, found in rows:
            w.writerow([date[:4], date, value, law, basis, found])
    with (out / "minimum_wage_check.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "year_pay_clp", "monthly_clp",
                    "december_level_clp"])
        for y in sorted(pay):
            w.writerow([y, pay[y], f"{pay[y] / 12:.0f}", by_month[(y, 12)]])
    print("  -> people/minimum_wage_levels_check.csv, "
          "people/minimum_wage_check.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
