"""Semantic boundaries behind Portugal's twelve plates."""
from __future__ import annotations

import csv
import pytest

from core.country import Country
from core.render import load_plates
from tests.probe import plate

SLUG = "portugal"
DATA = Country.load(SLUG).data_dir / "published"


def rows(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(x for x in fh if not x.startswith("#")))


def years(name):
    return {int(r["year"]): r for r in rows(name)}


def num(row, key):
    return float(row[key])


def test_registry_is_the_twelve_topic_spine():
    got = load_plates(Country.load(SLUG))
    assert [p.filename for p in got] == [
        "01-economy.png", "02-fiscal.png", "03-spending.png",
        "04-trade.png", "05-markets.png", "06-credit.png",
        "07-people.png", "08-world.png", "09-demography.png",
        "10-security.png", "11-mortality.png", "12-migration.png"]


def test_economy_uses_current_growth_and_keeps_price_definitions():
    g = years("gdp_estat")
    panel = plate(SLUG, "plate_economy").panel("Real GDP growth")
    assert panel.bars()[14] == pytest.approx(num(g[2020], "real_growth"))
    prices = plate(SLUG, "plate_economy").panel("Consumer prices")
    assert set(prices.legend_labels()) >= {"INE CPI", "Eurostat HICP"}


def test_fiscal_panels_share_the_general_government_perimeter():
    f = years("deficit_estat")
    panel = plate(SLUG, "plate_fiscal").panel("Overall and primary")
    assert panel.points("Primary balance")[2024] == pytest.approx(num(f[2024], "primary"))
    assert num(f[2010], "deficit") == pytest.approx(-11.4)


def test_trade_destinations_use_all_goods_exports():
    t = years("goods_trade_ine")[2025]
    want = num(t, "exports_es_eur") / num(t, "exports_mundo_eur") * 100
    panel = plate(SLUG, "plate_trade").panel("Goods export destinations")
    assert panel.points("Spain")[2025] == pytest.approx(want)


def test_equity_slot_does_not_publish_a_2013_base_as_2006_base():
    panel = plate(SLUG, "plate_markets").panel("Main equity index")
    assert not panel.data_lines()
    assert any("data not available" in text.lower() for text in panel.texts())


def test_credit_keeps_the_stock_and_ratio_concepts():
    h = years("household_debt_bpstat")
    panel = plate(SLUG, "plate_credit").panel("Household debt")
    line = panel.data_lines()[0]
    points = dict(zip(map(int, line.get_xdata()), line.get_ydata()))
    assert points[2025] == pytest.approx(
        num(h[2025], "housing_pct_gdp") + num(h[2025], "consumption_other_pct_gdp"))
    assert num(years("npl_bpstat")[2015], "npl_ratio") == pytest.approx(17.5)


def test_silc_year_convention_is_not_spliced_to_ine():
    ine, estat = years("gini_ine"), years("gini_estat")
    assert num(ine[2024], "gini") == pytest.approx(num(estat[2025], "silc"))


def common(name):
    path = Country.load(SLUG).data_dir / "common" / f"{name}.csv"
    with path.open(encoding="utf-8") as fh:
        got = csv.DictReader(x for x in fh if not x.startswith("#"))
        return {int(r["year"]): r for r in got}


def common_points(plate_fn, title, key):
    ax = plate(SLUG, plate_fn).panel(title).ax
    lines = [ln for ln in ax.get_lines() if ln.get_gid() == f"{key}.common"]
    assert lines, f"{key}: no common line"
    return {int(x): float(y) for ln in lines
            for x, y in zip(ln.get_xdata(), ln.get_ydata())}


def test_minimum_wage_is_the_fourteen_payment_rmmg_at_ppp():
    """Eurostat quotes the RMMG on a twelve-month basis (legal monthly
    amount x 14 / 12), so the column is already the year's pay / 12; the
    slot divides it by the IMF PPPEX. 2025: EUR 870 x 14 / 12 = 1,015,
    / 0.567 = 1,790 international $ a month."""
    wages, ppp = years("minimum_wage_estat"), common("imf_ppp")
    assert num(wages[2025], "eur_month_jan") == pytest.approx(870 * 14 / 12,
                                                              abs=0.01)
    pts = common_points("plate_people", "Minimum wage at PPP",
                        "people.minimum_wage")
    for y in (2006, 2025):
        assert pts[y] == pytest.approx(num(wages[y], "eur_month_jan")
                                       / num(ppp[y], "ppp_lcu_per_intl"))
    assert pts[2025] == pytest.approx(1790.1, abs=0.1)
    # 2026 has a statutory rate but no IMF actual PPP rate: not drawn.
    assert 2026 in wages and 2026 not in pts and max(pts) == 2025


def test_common_yardsticks_draw_the_csv_values():
    ppp, npl, who = common("imf_ppp"), common("wb_npl"), common("who_gho")
    gdp = common_points("plate_economy", "GDP per person at PPP",
                        "economy.gdp_per_person")
    assert max(gdp) == 2025
    assert gdp[2025] == pytest.approx(num(ppp[2025],
                                          "gdp_per_person_ppp_intl"))
    assert gdp[2025] == pytest.approx(50083)
    bad = common_points("plate_credit", "Non-performing loans", "credit.npl")
    assert max(bad) == 2025 and bad[2025] == pytest.approx(2.34)
    assert bad[2015] == pytest.approx(num(npl[2015], "npl_pct_of_loans"))
    sui = common_points("plate_security", "Suicide rate", "security.suicide")
    road = common_points("plate_security", "Road traffic deaths",
                         "security.road_deaths")
    assert max(sui) == max(road) == 2023
    assert sui[2023] == pytest.approx(num(who[2023],
                                          "suicide_age_std_per_100k")) == 8.6
    assert road[2023] == pytest.approx(num(who[2023],
                                           "road_deaths_per_100k")) == 6.6


def test_gini_is_pips_on_the_poverty_rows():
    pts = common_points("plate_people", "Inequality, Gini", "people.gini")
    pip = years("poverty_pip")
    assert pts == pytest.approx({y: num(r, "gini") for y, r in pip.items()})
    assert max(pts) == 2023


def test_common_poverty_is_pips_line_and_arop_lives_in_the_lens():
    """people.poverty draws PIP's US$15 line (income year), latest 2023 =
    8.5%, in two comparability spells never joined across 2020/2021; the
    Eurostat at-risk-of-poverty rate (survey year) is the lens only."""
    fig = plate(SLUG, "plate_people")
    ax = fig.panel("Poverty at a common line").ax
    segs = [dict(zip(map(int, ln.get_xdata()), map(float, ln.get_ydata())))
            for ln in ax.get_lines() if ln.get_gid() == "poverty.common.15"]
    pts = {y: v for seg in segs for y, v in seg.items()}
    pip = years("poverty_pip")
    assert pts == pytest.approx({y: num(r, "below_15_pct")
                                 for y, r in pip.items()})
    assert max(pts) == 2023 and pts[2023] == pytest.approx(8.5)
    assert len(segs) == 2 and max(segs[0]) == 2020 and min(segs[1]) == 2021
    lens = fig.panel("national definition").points("At risk of poverty")
    arop = years("poverty_estat")
    assert lens[2025] == pytest.approx(num(arop[2025], "arop60"))


def test_cpi_is_the_complete_comparable_2012_2025_run():
    cpi = years("cpi_ti")
    assert sorted(cpi) == list(range(2012, 2026))
    assert num(cpi[2012], "score") == 63
    assert num(cpi[2025], "score") == 56
    panel = plate(SLUG, "plate_world").panel("Corruption Perceptions Index")
    line = panel.data_lines()[0]
    points = dict(zip(map(int, line.get_xdata()), map(float, line.get_ydata())))
    assert points[2012] == 63 and points[2025] == 56


def test_demography_rates_use_the_revised_population():
    d = years("demography_ine")
    panel = plate(SLUG, "plate_demography").panel("Births and deaths")
    want = num(d[2023], "births_nuts2024") / num(d[2023], "population") * 1000
    assert panel.points("Births")[2023] == pytest.approx(want)


def test_homicide_systems_remain_two_lines():
    panel = plate(SLUG, "plate_security").panel("Homicide rate")
    assert set(panel.legend_labels()) == {"Police-recorded offences", "Death certificates"}
    assert panel.points("Police-recorded")[2022] != panel.points("Death certificates")[2022]


def test_excess_deaths_use_a_fixed_2015_2019_baseline():
    d = years("demography_estat")
    base = sum(num(d[y], "deaths") for y in range(2015, 2020)) / 5
    panel = plate(SLUG, "plate_mortality").panel("Excess deaths")
    want = [(num(d[y], "deaths") / base - 1) * 100 for y in d
            if y >= 2015 and d[y]["deaths"]]
    assert max(panel.bars()) == pytest.approx(max(want))


def test_migration_uses_published_net_not_flow_subtraction():
    net = years("net_migration_ine")[2021]
    imm, emi = years("immigration_ine")[2021], years("emigration_ine")[2021]
    assert num(net, "net_nuts2024") != num(imm, "immigrants") - num(emi, "emigrants")
    assert num(net, "net_nuts2024") == pytest.approx(250079)


def test_first_permits_are_labelled_as_administrative_events():
    assert num(years("permits_estat")[2025], "first_permits") == pytest.approx(310639)
    panel = plate(SLUG, "plate_migration").panel("First residence permits")
    assert any("Administrative events" in text for text in panel.texts())
