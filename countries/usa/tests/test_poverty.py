"""The people plate's poverty panels: the common line and the Census lens.

The canonical panel is the atlas's US$15-a-day line from the World Bank
PIP (CPS ASEC via LIS, disposable income); the Census official (OPM) and
supplemental (SPM) measures are national definitions and live in the lens,
each its own line, never joined to the other or to the PIP series.
"""
from __future__ import annotations

import csv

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


def test_the_common_panel_draws_the_pip_csv_at_us15():
    pip = column("social/poverty_pip.csv", "below_15_pct")
    assert pip[2024] == pytest.approx(3.4)
    pts = plate("usa", "plate_people").panel(
        spine.POVERTY_TITLE).points(spine.POVERTY_LABEL)
    assert max(pts) == 2024
    assert pts[2024] == pytest.approx(pip[2024])
    assert {int(y) for y in pts} == set(pip)


def test_the_census_measures_live_in_the_lens_unspliced():
    lens = plate("usa", "plate_people").panel("Census definitions")
    opm = lens.points("official measure (OPM), all people")
    spm = lens.points("supplemental measure (SPM), all people")
    assert opm == pytest.approx(
        {float(y): v for y, v in column("social/poverty.csv", "opm_all").items()})
    assert min(spm) == 2009  # SPM starts in 2009; nothing carried back
    assert spm[2021] == pytest.approx(7.7)
    assert lens.points("SPM, under 18")[2021] == pytest.approx(5.1)
