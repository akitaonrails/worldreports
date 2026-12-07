#!/usr/bin/env python3
"""Fetch Vietnam's regional statutory minimum wages from the Official Gazette.

Usage:  python3 -I countries/vietnam/fetch/fetch_gazette.py

Vietnam has no single national minimum wage. The Government sets one by
decree for the whole country, as four monthly rates by region (vùng I to
IV; Labour Code 2019 Art. 91, earlier Art. 91 of the 2012 Code), and the
employer's location decides which applies. Region IV, the lowest, is the
floor below which no full-time employee anywhere in Vietnam may be paid.

Routes tried on 2026-12-07:
  vanban.chinhphu.vn (Government legal-document portal)   403 to any client
  vbpl.vn (Ministry of Justice law database), full text    403; its API
      gateway vbpl-bientap-gateway.moj.gov.vn              connect timeout
  molisa.gov.vn / moha.gov.vn (labour ministry, now MoHA)  connect timeout
  ILOSTAT DF_EAR_INEE_CUR_NB, VNM                          answers, but is a
      different statistic: the median of the four regions to 2022, then
      region I from 2023, and the July rate rather than the year's pay in
      the years a decree changed mid-year; not used, kept as a check only.
  congbao.chinhphu.vn (Official Gazette, Công báo)          works: its search
      API resolves each decree, and congbaocdn.chinhphu.vn serves the
      gazetted PDF. This fetcher reads that route.

Each decree's PDF is checked for the %PDF signature, turned to text with
`pdftotext` (poppler) and must state its four monthly rates in đồng/tháng,
in order, matching the values in DECREES (read off the gazetted text). The
date from which the rates apply is also in DECREES and is asserted against
the text. The annual columns are the year's pay ÷ 12: each decree weighted
by the months it was in force (2022 and 2024 changed on 1 July). Vietnam
has no statutory 13th-month salary (a Tết bonus is at the employer's
discretion, Labour Code 2019 Art. 104), so 12 payments a year.

The series starts in 2012: Decree 70/2011 (from 1 October 2011) was the
first to apply one schedule to domestic and foreign-invested firms alike;
before it the two had separate decrees and 2011 mixed both regimes.

Writes a review sidecar, never the curated file:

    data/social/minimum_wage_from_gazette.csv

Promote it to data/social/minimum_wage.csv after reviewing the diff.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "social" / "minimum_wage_from_gazette.csv"
CACHE = HERE.parent / "cache" / "gazette"
SEARCH = "https://api-searchcongbao.chinhphu.vn/search/all"
UA = {"User-Agent": "Mozilla/5.0 (worldreports-fetch)",
      "Content-Type": "application/json"}
FIRST, LAST = 2012, 2026

#: decree -> (rates apply from (year, month), monthly rates region I..IV in
#: đồng, the phrase the text uses for that date)
DECREES = {
    "70/2011/NĐ-CP": ((2011, 10), (2_000_000, 1_780_000, 1_550_000, 1_400_000),
                      "áp dụng từ ngày 01 tháng 10 năm 2011"),
    "103/2012/NĐ-CP": ((2013, 1), (2_350_000, 2_100_000, 1_800_000, 1_650_000),
                       "áp dụng từ ngày 01 tháng 01 năm 2013"),
    "182/2013/NĐ-CP": ((2014, 1), (2_700_000, 2_400_000, 2_100_000, 1_900_000),
                       "áp dụng từ ngày 01 tháng 01 năm 2014"),
    "103/2014/NĐ-CP": ((2015, 1), (3_100_000, 2_750_000, 2_400_000, 2_150_000),
                       "kể từ ngày 01 tháng 01 năm 2015"),
    "122/2015/NĐ-CP": ((2016, 1), (3_500_000, 3_100_000, 2_700_000, 2_400_000),
                       "kể từ ngày 01 tháng 01 năm 2016"),
    "153/2016/NĐ-CP": ((2017, 1), (3_750_000, 3_320_000, 2_900_000, 2_580_000),
                       "từ ngày 01 tháng 01 năm 2017"),
    "141/2017/NĐ-CP": ((2018, 1), (3_980_000, 3_530_000, 3_090_000, 2_760_000),
                       "thực hiện từ ngày 01 tháng 01 năm 2018"),
    "157/2018/NĐ-CP": ((2019, 1), (4_180_000, 3_710_000, 3_250_000, 2_920_000),
                       "từ ngày 01 tháng 01 năm 2019"),
    "90/2019/NĐ-CP": ((2020, 1), (4_420_000, 3_920_000, 3_430_000, 3_070_000),
                      "từ ngày 01 tháng 01 năm 2020"),
    "38/2022/NĐ-CP": ((2022, 7), (4_680_000, 4_160_000, 3_640_000, 3_250_000),
                      "kể từ ngày 01 tháng 7 năm 2022"),
    "74/2024/NĐ-CP": ((2024, 7), (4_960_000, 4_410_000, 3_860_000, 3_450_000),
                      "từ ngày 01 tháng 7 năm 2024"),
    "293/2025/NĐ-CP": ((2026, 1), (5_310_000, 4_730_000, 4_140_000, 3_700_000),
                       "từ ngày 01 tháng 01 năm 2026"),
}
COLS = ("region_i_vnd_month", "region_ii_vnd_month",
        "region_iii_vnd_month", "region_iv_vnd_month")


def post(query: str) -> dict:
    body = json.dumps({"filters": {}, "page": 1, "page_size": 10,
                       "query": query}).encode()
    req = urllib.request.Request(SEARCH, data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        if "json" not in r.headers.get("Content-Type", ""):
            sys.exit(f"gazette search: not JSON for {query}")
        return json.load(r)


def pdf_url(number: str) -> str:
    """The gazetted PDF of one decree, resolved through the search API."""
    for hit in post(number).get("data", []):
        doc = hit.get("data", {})
        if hit.get("type") == "van_ban" and doc.get("so_ky_hieu") == number:
            files = [f["duong_dan"] for f in doc["danh_sach_tep_van_ban"]
                     if not f["duong_dan"].endswith(".doc")]
            if files:
                return files[0]
    sys.exit(f"gazette search: {number} not found")


def text(number: str) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / (number.split("/NĐ")[0].replace("/", "-") + ".pdf")
    if not path.exists():
        req = urllib.request.Request(pdf_url(number), headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
        if not raw.startswith(b"%PDF"):
            sys.exit(f"{number}: not a PDF (got {raw[:40]!r})")
        path.write_bytes(raw)
    out = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                         check=True, capture_output=True, text=True).stdout
    return " ".join(out.split())


def check(number: str, rates: tuple, phrase: str) -> None:
    t = text(number)
    if number.split("/")[0] not in t or "lương tối thiểu" not in t:
        sys.exit(f"{number}: the gazetted text is not this decree")
    if phrase not in t:
        sys.exit(f"{number}: no '{phrase}' in the text")
    pos = -1
    for v in rates:
        s = f"{v:,}".replace(",", ".")
        nxt = t.find(s, pos + 1)
        if nxt < 0:
            sys.exit(f"{number}: rate {s} not in the text (or out of order)")
        pos = nxt
    print(f"  {number}: {' / '.join(f'{v:,}' for v in rates)} ✓")


def in_force(year: int, month: int) -> tuple[str, tuple]:
    """The decree whose rates applied in that month."""
    best = None
    for number, (start, rates, _) in DECREES.items():
        if start <= (year, month) and (best is None or start > best[0]):
            best = (start, number, rates)
    return best[1], best[2]


def main() -> None:
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext (poppler-utils) is needed to read the decrees")
    print("Official Gazette: regional minimum wage decrees")
    for number, (_, rates, phrase) in DECREES.items():
        check(number, rates, phrase)
    rows = []
    for y in range(FIRST, LAST + 1):
        months = [in_force(y, m) for m in range(1, 13)]
        avg = [sum(r[i] for _, r in months) / 12 for i in range(4)]
        names = []
        for n, _ in months:
            if n not in names:
                names.append(n)
        detail = "; ".join(
            f"{n} {sum(1 for x, _ in months if x == n)} mo" for n in names)
        rows.append((y, avg, detail))
    by = {y: a for y, a, _ in rows}
    # Known values: a whole year under one decree, and a July change.
    assert by[2020][3] == 3_070_000, by[2020]
    assert by[2022][3] == (3_070_000 + 3_250_000) / 2, by[2022]
    assert by[2025][0] == 4_960_000, by[2025]
    for a, b in zip(rows, rows[1:]):
        assert all(x <= z for x, z in zip(a[1], b[1])), (a, b)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "# Official Gazette of Vietnam (congbao.chinhphu.vn), Government "
            "decrees on regional minimum wages; monthly rate in đồng for "
            "each region, year's pay ÷ 12 (months in force weighted; no "
            "statutory 13th month); fetched "
            f"{date.today().isoformat()}\n")
        fh.write("year," + ",".join(COLS) + ",decrees_in_force\n")
        for y, avg, detail in rows:
            fh.write(f"{y}," + ",".join(f"{v:.0f}" for v in avg)
                     + f",{detail}\n")
    print(f"  {OUT.relative_to(HERE.parent)}  {len(rows)} rows")
    print("Done. Diff the sidecar before adopting.")


if __name__ == "__main__":
    main()
