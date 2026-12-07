"""The six common-yardstick slots draw exactly the committed common files.

core/spine.py COMMON: one publisher for every country. These tests pin the
USA's readings, and the minimum-wage conversion, to the CSVs.
"""
from __future__ import annotations

import csv
import datetime as dt

import pytest

from core import spine
from core.country import Country
from tests.probe import plate

DATA = Country.load("usa").data_dir


def column(rel: str, col: str) -> dict[int, float]:
    with (DATA / rel).open(encoding="utf-8") as fh:
        rows = csv.DictReader(ln for ln in fh if not ln.startswith("#"))
        return {int(r["year"]): float(r[col]) for r in rows
                if (r.get(col) or "").strip()}


def drawn(builder: str, key: str) -> dict[float, float]:
    c = spine.COMMON[key]
    return plate("usa", builder).panel(spine.SLOTS[key].indicator).points(
        c.label)


@pytest.mark.parametrize("builder,key,rel,col,last,value", [
    ("plate_economy", "economy.gdp_per_person", "common/imf_ppp.csv",
     "gdp_per_person_ppp_intl", 2025, 90267),
    ("plate_credit", "credit.npl", "common/wb_npl.csv", "npl_pct_of_loans",
     2025, 0.96),
    ("plate_violence", "security.suicide", "common/who_gho.csv",
     "suicide_age_std_per_100k", 2023, 13.3),
    ("plate_violence", "security.road_deaths", "common/who_gho.csv",
     "road_deaths_per_100k", 2023, 18.4),
    ("plate_people", "people.gini", "social/poverty_pip.csv", "gini", 2024,
     41.8),
])
def test_the_common_slot_draws_its_csv(builder, key, rel, col, last, value):
    csv_vals = column(rel, col)
    pts = drawn(builder, key)
    assert max(pts) == last
    assert pts[last] == pytest.approx(value)
    assert pts == pytest.approx({float(y): v for y, v in csv_vals.items()
                                 if y in {int(p) for p in pts}})
    assert {int(y) for y in pts} == {y for y in csv_vals if 2006 <= y}


def test_minimum_wage_is_the_years_pay_over_12_at_ppp():
    jan = column("social/minimum_wage.csv", "federal_min_jan1")
    dec = column("social/minimum_wage.csv", "federal_min_dec31")
    ppp = column("common/imf_ppp.csv", "ppp_lcu_per_intl")
    pts = drawn("plate_people", "people.minimum_wage")
    # 2007: $5.15 to 23 July (204 days), $5.85 from 24 July (161 days),
    # 40 h × 52 weeks ÷ 12, no extra salaries, ÷ PPPEX (1 for the US).
    before = (dt.date(2007, 7, 24) - dt.date(2007, 1, 1)).days
    hourly = (jan[2007] * before + dec[2007] * (365 - before)) / 365
    assert before == 204
    assert pts[2007] == pytest.approx(hourly * 40 * 52 / 12 / ppp[2007])
    assert pts[2007] == pytest.approx(946.19, abs=0.01)
    assert pts[2025] == pytest.approx(7.25 * 40 * 52 / 12)  # 1,256.67
    assert 2026 not in pts          # no PPP rate yet: left out, not filled
    assert max(pts.values()) <= 3000
