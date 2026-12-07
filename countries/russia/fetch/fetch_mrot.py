#!/usr/bin/env python3
"""Build Russia's statutory minimum wage (МРОТ) from the acts that set it.

Usage:  python3 -I countries/russia/fetch/fetch_mrot.py

The МРОТ is a federal monthly floor for a worker who has worked the full
monthly norm of hours (Labour Code arts. 133, 91: a 40-hour week). It is
set by amendments to article 1 of Federal Law 82-FZ of 19.06.2000, one
amendment per change, and once (June 2022) by Government decree 973
under Federal Law 46-FZ of 08.03.2022. There is no 13th salary in
Russian law, so a year's statutory pay is the sum of the twelve monthly
rates in force, and "the year's pay ÷ 12" is their month-weighted mean.

WHY NOT A STATISTICAL SERIES
----------------------------
Routes tried 2026-12-07 and what they gave:

* Rosstat, folder/13397 ("Уровень жизни"): lists garant.xlsx /
  soc-garant.xlsx / Soc_garant.htm ("Размеры основных социальных гарантий"),
  but every one answers HTTP 404 with the site's HTML page, while other
  mediabank files on the same host answer 200. Not staged.
* fedstat.ru (EMISS) search: HTTP 403.
* mintrud.gov.ru/opendata: 200, no МРОТ dataset (2026-10-25 review).
* ILOSTAT DF_EAR_INEE_CUR_NB (RUS, LCU): one value a year, the rate in
  force at the END of the year, and 2023 reads 16,642 where the law says
  16,242 (a transcription error). Used here only as a cross-check.
* OECD DSD_EARNINGS@MW_CURP (RUS, RUB, monthly): meant as the year's
  average, and it matches the month-weighted mean of the acts in most
  years, but not in 2006 (1,100 for 1,000), 2007 (2,300 for 1,500),
  2016 (6,204 for 6,852) or 2022 (14,450 for 14,700). Cross-check only.

So the series is built from the acts themselves, read off the official
text on kremlin.ru (Президент России, "Банк документов"); for the two
acts kremlin.ru does not carry as text, the official publication portal
(publication.pravo.gov.ru) holds only a scanned PDF, and their amounts are
fixed here and checked against both international republications.

Writes a review sidecar, never the curated file:

    data/people/minimum_wage_from_law.csv

Promote it to data/people/minimum_wage.csv after reviewing the diff.
"""
from __future__ import annotations

import csv
import html
import io
import re
import signal
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "people" / "minimum_wage_from_law.csv"
CACHE = HERE.parent / "cache"
FIRST, LAST = 2006, 2026
UA = {"User-Agent": "worldreports-fetch"}

#: kremlin.ru act id -> the (year, month, roubles) amendments its article 1
#: sets. The page text is parsed and must say exactly this.
ACTS = {
    21863: ("29.12.2004 No 198-FZ", [(2005, 1, 720), (2005, 9, 800),
                                     (2006, 5, 1100)]),
    25409: ("20.04.2007 No 54-FZ", [(2007, 9, 2300)]),
    27665: ("24.06.2008 No 91-FZ", [(2009, 1, 4330)]),
    33235: ("01.06.2011 No 106-FZ", [(2011, 6, 4611)]),
    36433: ("03.12.2012 No 232-FZ", [(2013, 1, 5205)]),
    37844: ("02.12.2013 No 336-FZ", [(2014, 1, 5554)]),
    39114: ("01.12.2014 No 408-FZ", [(2015, 1, 5965)]),
    40302: ("14.12.2015 No 376-FZ", [(2016, 1, 6204)]),
    40839: ("02.06.2016 No 164-FZ", [(2016, 7, 7500)]),
    41526: ("19.12.2016 No 460-FZ", [(2017, 7, 7800)]),
    42663: ("28.12.2017 No 421-FZ", [(2018, 1, 9489)]),
    42869: ("07.03.2018 No 41-FZ", [(2018, 5, 11163)]),
    43980: ("25.12.2018 No 481-FZ", [(2019, 1, 11280)]),
    45062: ("27.12.2019 No 463-FZ", [(2020, 1, 12130)]),
    47324: ("06.12.2021 No 406-FZ", [(2022, 1, 13890)]),
    48689: ("19.12.2022 No 522-FZ", [(2023, 1, 16242)]),
    50004: ("27.11.2023 No 548-FZ", [(2024, 1, 19242)]),
    51251: ("29.10.2024 No 365-FZ", [(2025, 1, 22440)]),
    52618: ("28.11.2025 No 429-FZ", [(2026, 1, 27093)]),
}

#: Acts published only as scans (publication.pravo.gov.ru). Read by eye
#: on 2026-12-07 and checked below against ILOSTAT and the OECD.
SCANNED = {
    # Federal Law 29.12.2020 No 473-FZ, art. 3: "с 1 января 2021 года в
    # сумме 12 792 рубля в месяц" (eoNumber 0001202012290119, p. 8).
    (2021, 1): 12792,
    # Government decree 28.05.2022 No 973, item 1: the МРОТ in force from
    # 1 January 2022 rises by 10% from 1 June 2022: 13,890 x 1.1 = 15,279
    # (eoNumber 0001202205300031).
    (2022, 6): 15279,
}

MON = {"января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5,
       "июня": 6, "июля": 7, "августа": 8, "сентября": 9, "октября": 10,
       "ноября": 11, "декабря": 12}

ILO = ("https://sdmx.ilo.org/rest/data/ILO,DF_EAR_INEE_CUR_NB/RUS..."
       "?startPeriod=2005&format=csv")
OECD = ("https://sdmx.oecd.org/public/rest/data/"
        "OECD.ELS.SAE,DSD_EARNINGS@MW_CURP,/RUS.......?startPeriod=2005")
#: Known disagreements with the acts, documented in the docstring.
ILO_KNOWN_BAD = {2023}
OECD_KNOWN_BAD = {2006, 2007, 2015, 2016, 2022}


def _deadline(signum, frame):
    raise TimeoutError("no complete answer within 60 s")


signal.signal(signal.SIGALRM, _deadline)


def get(url: str, accept: str | None = None) -> str:
    """GET with retries: kremlin.ru stalls a client that asks for many
    acts in a row, so requests are spaced and a stalled one is retried."""
    headers = dict(UA)
    if accept:
        headers["Accept"] = accept
    last = None
    for attempt in range(4):
        time.sleep(2 * attempt + 1)
        # A whole-request deadline: a stalled body can outlive the
        # per-socket-operation timeout indefinitely.
        signal.alarm(60)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="replace")
        except (OSError, TimeoutError) as e:
            last = e
            print(f"    retry {attempt + 1}: {e}", file=sys.stderr)
        finally:
            signal.alarm(0)
    sys.exit(f"cannot fetch {url}: {last}")


def read_act(act_id: int) -> list[tuple[int, int, int]]:
    """The (year, month, roubles) amounts an act's text sets. A page that
    parsed as an act is cached (cache/ is git-ignored), so a run that
    kremlin.ru throttles part-way resumes instead of starting over."""
    cached = CACHE / f"kremlin_act_{act_id}.html"
    page = (cached.read_text(encoding="utf-8") if cached.exists()
            else get(f"http://kremlin.ru/acts/bank/{act_id}"))
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    if "Федеральный закон" not in text:
        sys.exit(f"kremlin.ru/acts/bank/{act_id}: not an act page")
    CACHE.mkdir(exist_ok=True)
    cached.write_text(page, encoding="utf-8")
    return [(int(y), MON[m], int(re.sub(r"\D", "", v))) for m, y, v in
            re.findall(r"с 1 (\w+) (\d{4}) года в сумме ([\d\s ]+?) "
                       r"рубл", text)]


def sdmx(url: str, keep) -> dict[int, float]:
    rows = csv.DictReader(io.StringIO(get(
        url, "application/vnd.sdmx.data+csv; charset=utf-8")))
    out = {}
    for r in rows:
        if keep(r) and r.get("OBS_VALUE"):
            out[int(r["TIME_PERIOD"])] = float(r["OBS_VALUE"])
    if not out:
        sys.exit(f"no rows from {url}")
    return out


def main() -> None:
    changes: dict[tuple[int, int], int] = dict(SCANNED)
    for act_id, (name, expected) in ACTS.items():
        print(f"  {name}", flush=True)
        got = read_act(act_id)
        if got != expected:
            sys.exit(f"{name} (kremlin.ru {act_id}): expected {expected}, "
                     f"the text says {got}")
        changes.update({(y, m): v for y, m, v in expected})

    def in_force(y: int, m: int) -> int:
        return changes[max(k for k in changes if k <= (y, m))]

    avg = {y: sum(in_force(y, m) for m in range(1, 13)) / 12
           for y in range(FIRST, LAST + 1)}
    dec = {y: in_force(y, 12) for y in range(FIRST, LAST + 1)}
    # Hand-checked: 2018 is 4 x 9,489 + 8 x 11,163 = 10,605 a month.
    assert round(avg[2018]) == 10605, avg[2018]

    ilo = sdmx(ILO, lambda r: r["CUR"] == "CUR_TYPE_LCU")
    oecd = sdmx(OECD, lambda r: r["PAY_PERIOD"] == "M"
                and r["UNIT_MEASURE"] == "RUB")
    for y in range(FIRST, LAST + 1):
        if y in ilo and abs(ilo[y] - dec[y]) > 1:
            print(f"  ILOSTAT {y}: {ilo[y]:,.0f} vs in force in December "
                  f"{dec[y]:,}")
            if y not in ILO_KNOWN_BAD:
                sys.exit("an undocumented ILOSTAT disagreement: review it")
        if y in oecd and abs(oecd[y] - avg[y]) > 1:
            print(f"  OECD {y}: {oecd[y]:,.0f} vs year mean {avg[y]:,.0f}")
            if y not in OECD_KNOWN_BAD:
                sys.exit("an undocumented OECD disagreement: review it")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        f.write("# Russia statutory minimum wage (МРОТ), roubles a month for "
                "a full monthly norm of hours, from Federal Law 82-FZ art. 1 "
                "as amended (kremlin.ru act texts) and Government decree "
                "973/2022; mrot_rub_month_avg = mean of the 12 monthly rates "
                "in force (= the year's pay / 12, no 13th salary in law); "
                f"mrot_rub_month_dec = rate in force in December; fetched "
                f"{date.today()}\n")
        w = csv.writer(f)
        w.writerow(["year", "mrot_rub_month_avg", "mrot_rub_month_dec"])
        for y in range(FIRST, LAST + 1):
            w.writerow([y, f"{avg[y]:.2f}", dec[y]])
    print(f"wrote {OUT.name}: {FIRST}–{LAST}")


if __name__ == "__main__":
    main()
