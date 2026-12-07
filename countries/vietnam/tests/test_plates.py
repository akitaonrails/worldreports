"""Semantic boundaries asserted by Vietnam's twelve plates."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from core.country import Country
from core.render import load_plates
from tests.probe import plate

SLUG = "vietnam"
DATA = Country.load(SLUG).data_dir


def rows(rel):
    with (DATA / rel).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(x for x in fh if not x.startswith("#")))


def years(rel, col):
    return {int(r["year"]): float(r[col]) for r in rows(rel)
            if (r.get(col) or "").strip()}


def test_registry_is_twelve_spine_topics():
    p = load_plates(Country.load(SLUG))
    assert [x.filename for x in p] == [
        "01-economy.png","02-fiscal.png","03-spending.png","04-trade.png",
        "05-markets.png","06-credit.png","07-people.png","08-world.png",
        "09-demography.png","10-security.png","11-mortality.png","12-migration.png"]
    assert [x.topic for x in p] == ["economy","fiscal","spending","trade","markets","credit","people","world","demography","security","mortality","migration"]


def common(slug_plate, key):
    """{year: value} of a common-yardstick line, and the panel's other
    labelled lines (there must be none)."""
    from core import spine
    panel = plate(SLUG, slug_plate).panel(spine.SLOTS[key].indicator)
    pts, other = {}, []
    for ln in panel.ax.get_lines():
        if ln.get_gid() == f"{key}.common":
            pts.update({int(x): float(y)
                        for x, y in zip(ln.get_xdata(), ln.get_ydata())})
        elif not ln.get_label().startswith("_"):
            other.append(ln.get_label())
    return pts, other


@pytest.mark.parametrize("name,key,rel,col,year,known", [
    ("plate_economy", "economy.gdp_per_person", "common/imf_ppp.csv",
     "gdp_per_person_ppp_intl", 2025, 17962),
    ("plate_credit", "credit.npl", "common/wb_npl.csv", "npl_pct_of_loans",
     2024, 4.85),
    ("plate_security", "security.suicide", "common/who_gho.csv",
     "suicide_age_std_per_100k", 2023, 10.0),
    ("plate_security", "security.road_deaths", "common/who_gho.csv",
     "road_deaths_per_100k", 2023, 12.9),
    ("plate_people", "people.gini", "social/poverty_pip.csv", "gini",
     2022, 36.1),
])
def test_common_yardsticks_draw_the_csv_and_nothing_else(
        name, key, rel, col, year, known):
    pts, other = common(name, key)
    assert not other
    table = years(rel, col)
    assert pts == pytest.approx({y: v for y, v in table.items() if y in pts})
    assert max(pts) == year and pts[year] == pytest.approx(known)


def test_minimum_wage_is_region_iv_over_the_year_at_ppp():
    """The four-region decree schedule maps to the spine's statutory
    national minimum through region IV, the floor binding everywhere:
    the year's pay ÷ 12 (12 payments, July decrees weighted by months in
    force) divided by the IMF PPP rate."""
    pts, other = common("plate_people", "people.minimum_wage")
    assert not other
    wage = years("social/minimum_wage.csv", "region_iv_vnd_month")
    ppp = years("common/imf_ppp.csv", "ppp_lcu_per_intl")
    for y in pts:
        assert pts[y] == pytest.approx(wage[y] / ppp[y])
    # 2024: Decree 38/2022 Jan-Jun, Decree 74/2024 from 1 July.
    assert wage[2024] == (3_250_000 * 6 + 3_450_000 * 6) / 12
    assert pts[2025] == pytest.approx(3_450_000 / 6991.79)
    assert round(pts[2025]) == 493
    # Starts with the unified schedule (Decree 70/2011); 2026 has no
    # IMF actual PPP rate, so it is not drawn.
    assert min(pts) == 2012 and max(pts) == 2025
    assert max(pts.values()) < 3000


def test_fiscal_lines_are_general_government():
    panel = plate(SLUG,"plate_fiscal").panel("Revenue and expenditure")
    table = years("fiscal/gg_finance.csv","revenue_pct_gdp")
    assert panel.points("General-government revenue")[2022] == pytest.approx(table[2022])


def test_trade_destinations_use_total_goods_exports():
    rr = [r for r in rows("trade/exports_by_partner.csv") if r["year"]=="2025"]
    total = float(next(r["exports_usd_mn"] for r in rr if r["kind"]=="total"))
    us = float(next(r["exports_usd_mn"] for r in rr if r["partner_iso3"]=="USA"))
    assert us/total*100 == pytest.approx(32.24, abs=0.01)
    assert plate(SLUG,"plate_trade").panel("destinations").points("USA")[2025] == pytest.approx(us/total*100)


def test_currency_index_is_inverted():
    rate = years("markets/usdvnd.csv","usdvnd_avg")
    line = plate(SLUG,"plate_markets").panel("VND against").data_lines()[0]
    points = dict(zip(line.get_xdata(),line.get_ydata()))
    assert points[2024] == pytest.approx(rate[2006]/rate[2024]*100)


def test_household_debt_is_pending_and_economy_wide_credit_stays_in_lens():
    household = plate(SLUG, "plate_credit").panel("Household debt")
    assert not household.data_lines()
    assert any("not household debt" in t for t in household.texts())

    lens = plate(SLUG, "plate_credit").panel("Lens")
    assert "Economy-wide private credit / GDP" in lens.legend_labels()


def test_commercial_lending_rates_do_not_fill_the_policy_slot():
    policy = plate(SLUG, "plate_markets").panel("Policy rate")
    assert not policy.data_lines()
    assert any("commercial lending rates" in t for t in policy.texts())

    lending = plate(SLUG, "plate_credit").panel("Average lending")
    assert "Short-term VND lending" in lending.legend_labels()


def test_poverty_panel_does_not_mix_households_and_people():
    p = plate(SLUG, "plate_people").panel("national line")
    assert p.legend_labels() == ["GSO-World Bank line, to 2008",
                                 "new line from 2010"]
    assert not any("household" in label.lower() for label in p.legend_labels())


def test_excess_deaths_requires_the_canonical_baseline():
    p = plate(SLUG, "plate_mortality").panel("Excess deaths")
    assert not p.data_lines()
    assert any("2015–2019 baseline" in t for t in p.texts())


def test_pip_gini_breaks_at_the_2010_survey_change():
    from core import spine
    p = plate(SLUG, "plate_people").panel(spine.SLOTS["people.gini"].indicator)
    segs = [sorted(int(x) for x in ln.get_xdata())
            for ln in p.ax.get_lines() if ln.get_gid() == "people.gini.common"]
    assert [(s[0], s[-1]) for s in segs] == [(2006, 2008), (2010, 2022)]


def test_covid_is_who_model_not_registered_deaths():
    p = plate(SLUG,"plate_mortality").panel("COVID-19")
    assert p.data_lines()
    assert any("WHO GHE model" in t for t in p.texts())


def test_migration_omits_the_2006_model_artefact():
    p = plate(SLUG,"plate_migration").panel("Net migration")
    assert 2006 not in set(p.data_lines()[0].get_xdata())
    assert any("artefact omitted" in t for t in p.texts())


def test_no_plate_reads_fetch_sidecars():
    import json
    prov=json.loads((DATA.parent/"provenance.json").read_text())
    assert not [f for fs in prov.values() for f in fs if "_from_" in f or "_check" in f]


def test_ti_cpi_is_drawn_from_the_reviewed_historical_series():
    cpi = years("international/cpi_ti.csv", "cpi_score")
    panel = plate(SLUG, "plate_world").panel("Corruption")
    assert panel.points("Transparency International")[2025] == \
        pytest.approx(cpi[2025])
    assert min(panel.points("Transparency International")) == 2012


def test_unavailable_disclosures_exist_in_every_published_language():
    import json

    ui = json.loads((Country.load(SLUG).dir / "ui.json").read_text())
    assert set(ui) == {"vi", "en", "pt"}
    assert all(locale["unavailable"] for locale in ui.values())


def test_poverty_slot_is_the_common_line_and_the_national_line_is_the_lens():
    from core import spine
    people = plate(SLUG, "plate_people")
    panel = people.panel(spine.POVERTY_TITLE)
    segs = [{int(x): float(y) for x, y in zip(ln.get_xdata(), ln.get_ydata())}
            for ln in panel.ax.get_lines() if ln.get_gid() == "poverty.common.15"]
    assert [(min(s), max(s)) for s in segs] == [(2006, 2008), (2010, 2022)]
    pip = years("social/poverty_pip.csv", "below_15_pct")
    assert segs[-1][2022] == pytest.approx(pip[2022]) == 58.0
    assert not any("national" in k for k in panel.lines())
    # The 2010 rebase of the national line is never bridged on the lens.
    lens = people.panel("national line")
    old, new = lens.points("to 2008"), lens.points("from 2010")
    assert max(old) == 2008 and min(new) == 2010
    assert new[2022] == pytest.approx(4.2)
