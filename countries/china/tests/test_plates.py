"""Semantic boundaries for China's harmonised-first publication."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest
import yaml

from core.country import Country
from core.render import load_plates
from tests.probe import plate, plate_names

SLUG = "china"
COUNTRY = Country.load(SLUG)
DATA = COUNTRY.data_dir


def rows(rel):
    with (DATA / rel).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(x for x in fh if not x.startswith("#")))


def by_year(rel):
    return {int(r["year"]): r for r in rows(rel)}


def col(rel, field):
    return {year: float(row[field]) for year, row in by_year(rel).items()
            if (row.get(field) or "").strip()}


def test_registry_is_the_complete_twelve_plate_spine():
    loaded = load_plates(COUNTRY)
    assert [p.filename for p in loaded] == [
        "01-economy.png", "02-fiscal.png", "03-spending.png",
        "04-trade.png", "05-markets.png", "06-credit.png",
        "07-people.png", "08-world.png", "09-demography.png",
        "10-security.png", "11-mortality.png", "12-migration.png",
    ]
    assert plate_names(SLUG) == sorted(f"plate_{p.topic}" for p in loaded)


def test_annual_series_only_prove_no_annual_contraction():
    config = yaml.safe_load((COUNTRY.dir / "country.yaml").read_text())
    assert config["bands"] == []
    growth = by_year("economy/gdp_growth_intl.csv")
    assert all(float(r["wb_real_growth_pct"]) > 0 for r in growth.values())
    assert all(float(r["imf_real_growth_pct"]) > 0 for r in growth.values())
    assert float(growth[2020]["wb_real_growth_pct"]) == pytest.approx(2.34)
    assert not (DATA / "economy/gdp_quarterly_nbs.csv").exists()
    manifest = yaml.safe_load((COUNTRY.dir / "SOURCES.yaml").read_text())
    pending = next(item for item in manifest["pending"]
                   if item["id"] == "quarterly-band-confirm")
    wording = pending["what"].lower()
    assert "pending" in wording
    assert "annual values cannot decide" in wording
    assert "does not assert no recession" in wording


def test_growth_keeps_world_bank_bars_and_imf_line_distinct():
    growth = by_year("economy/gdp_growth_intl.csv")
    panel = plate(SLUG, "plate_economy").panel("Real GDP growth")
    assert panel.points("IMF WEO")[2025] == pytest.approx(
        float(growth[2025]["imf_real_growth_pct"]))
    assert panel.bars()[-1] == pytest.approx(
        float(growth[2025]["wb_real_growth_pct"]))
    assert any("NBS national accounts unavailable" in t for t in panel.texts())


def test_unemployment_is_not_mislabelled_as_nbs_urban_rate():
    panel = plate(SLUG, "plate_economy").panel("Unemployment")
    assert panel.data_lines()[0].get_ydata()[-1] == pytest.approx(4.62)
    assert any("not the NBS surveyed urban rate" in t for t in panel.texts())


def test_fiscal_debt_declares_the_broad_imf_perimeter():
    panel = plate(SLUG, "plate_fiscal").panel("Gross debt")
    assert panel.points("IMF broad")[2025] == pytest.approx(98.6)
    text = " ".join(panel.texts())
    assert "MOF on-budget debt excludes LGFVs" in text
    assert "remain separate" in text


def test_imf_fiscal_flows_share_one_vintage_and_interest_is_derived():
    data = by_year("fiscal/finance_intl.csv")
    panel = plate(SLUG, "plate_fiscal").panel("Revenue and expenditure")
    assert panel.points("Revenue")[2025] == pytest.approx(25.01)
    assert panel.points("Expenditure")[2025] == pytest.approx(32.88)
    balances = plate(SLUG, "plate_fiscal").panel("Overall and primary")
    assert balances.points("Primary balance")[2025] == pytest.approx(-6.91)
    interest = plate(SLUG, "plate_fiscal").panel("Interest paid")
    assert interest.points("Interest paid")[2025] == pytest.approx(0.96)
    assert float(data[2025]["primary_balance_pct_gdp"]) - \
        float(data[2025]["overall_balance_pct_gdp"]) == pytest.approx(0.96)


def test_trade_balance_is_one_world_bank_vintage():
    trade = by_year("trade/trade_intl_openness.csv")
    expected = (float(trade[2025]["exports_pct_gdp"])
                - float(trade[2025]["imports_pct_gdp"]))
    panel = plate(SLUG, "plate_trade").panel("Trade balance")
    assert panel.bars()[-1] == pytest.approx(expected)
    assert expected == pytest.approx(4.18)


def test_comtrade_snapshot_uses_world_denominator_and_keeps_caveat():
    table = rows("trade/trade_comtrade_partner.csv")
    world = next(r for r in table if r["flow"] == "X" and r["partner"] == "World")
    us = next(r for r in table if r["flow"] == "X" and r["partner"] == "United States")
    expected = float(us["value_usd"]) / float(world["value_usd"]) * 100
    assert float(us["share_of_flow_pct"]) == pytest.approx(expected, abs=0.01)
    assert not any("Taiwan" in r["partner"] for r in table)
    canonical = plate(SLUG, "plate_trade").panel("Top export destinations")
    assert not canonical.lines()
    assert "requires a time series" in " ".join(canonical.texts())
    panel = plate(SLUG, "plate_trade").panel("Lens — top export destinations")
    assert any("Taiwan absent" in t for t in panel.texts())


def test_currency_direction_is_stronger_up_and_equity_is_converted_to_usd():
    fx = col("markets/fx_cny_per_usd.csv", "cny_per_usd_avg")
    panel = plate(SLUG, "plate_markets").panel("Renminbi against")
    points = panel.data_lines()[0].get_ydata()
    assert points[0] == pytest.approx(100)
    assert points[8] == pytest.approx(fx[2006] / fx[2014] * 100)

    sse = col("markets/sse_index.csv", "close")
    expected = sse[2025] / fx[2025] / (sse[2006] / fx[2006]) * 100
    equity = plate(SLUG, "plate_markets").panel("SSE Composite in US$")
    assert equity.points("SSE Composite")[2025] == pytest.approx(expected)


def common_points(panel, key):
    """{year: value} of a common-yardstick line, all its segments."""
    return {int(x): float(y) for ln in panel.ax.get_lines()
            if ln.get_gid() == f"{key}.common"
            for x, y in zip(ln.get_xdata(), ln.get_ydata())}


def only_common_lines(panel, key):
    labelled = [ln for ln in panel.data_lines()
                if not ln.get_label().startswith("_")]
    return all(ln.get_gid() == f"{key}.common" for ln in labelled)


def test_npl_is_the_common_imf_fsi_ratio():
    npl = col("common/wb_npl.csv", "npl_pct_of_loans")
    panel = plate(SLUG, "plate_credit").panel("Non-performing loans")
    drawn = common_points(panel, "credit.npl")
    assert drawn == pytest.approx(npl)
    assert max(drawn) == 2024 and drawn[2024] == pytest.approx(1.50)
    assert only_common_lines(panel, "credit.npl")


def test_gdp_per_person_is_the_imf_ppp_yardstick():
    ppp = col("common/imf_ppp.csv", "gdp_per_person_ppp_intl")
    panel = plate(SLUG, "plate_economy").panel("GDP per person at PPP")
    drawn = common_points(panel, "economy.gdp_per_person")
    # IMF projections after 2025 are never drawn.
    assert max(drawn) == 2025 and drawn[2025] == pytest.approx(29369)
    assert drawn == pytest.approx(ppp)
    assert only_common_lines(panel, "economy.gdp_per_person")
    assert not any("US$" in t for t in panel.texts())


def test_gini_is_pip_on_the_poverty_rows_broken_at_2013():
    pip = col("people/poverty_pip.csv", "gini")
    panel = plate(SLUG, "plate_people").panel("Inequality, Gini index")
    segs = [[int(x) for x in ln.get_xdata()] for ln in panel.ax.get_lines()
            if ln.get_gid() == "people.gini.common"]
    assert [(min(s), max(s)) for s in segs] == [(2008, 2012), (2013, 2022)]
    drawn = common_points(panel, "people.gini")
    assert drawn == pytest.approx(pip)
    assert drawn[2022] == pytest.approx(36.0)
    assert any("consumption" in t for t in panel.texts())
    assert only_common_lines(panel, "people.gini")


def test_bis_household_credit_and_private_dsr_are_not_conflated():
    household = by_year("credit/household_credit.csv")
    dsr = by_year("credit/private_dsr.csv")
    debt_panel = plate(SLUG, "plate_credit").panel("Household debt")
    assert debt_panel.points("Households and NPISH")[2025] == pytest.approx(58.0)
    lens = plate(SLUG, "plate_credit").panel("private-sector debt service")
    assert lens.points("Private non-financial sector")[2025] == pytest.approx(18.8)
    assert float(household[2025]["hh_credit_pct_gdp_q4"]) == 58.0
    assert float(dsr[2025]["private_dsr_pct_q4"]) == 18.8
    assert "never labelled household DSR" in " ".join(lens.texts())


def test_poverty_slot_is_the_common_line_broken_at_the_2013_spell():
    from core import spine
    people = plate(SLUG, "plate_people")
    panel = people.panel(spine.POVERTY_TITLE)
    segs = [{int(x): float(y) for x, y in zip(ln.get_xdata(), ln.get_ydata())}
            for ln in panel.ax.get_lines() if ln.get_gid() == "poverty.common.15"]
    # CRHS-CUHS/early CNIHS (to 2012) and CNIHS spell 2 (from 2013) never join.
    assert [(min(s), max(s)) for s in segs] == [(2008, 2012), (2013, 2022)]
    pip = by_year("people/poverty_pip.csv")
    assert {r["reporting_level"] for r in pip.values()} == {"national"}
    assert segs[-1][2022] == pytest.approx(float(pip[2022]["below_15_pct"])) == 57.0
    lo = [ln for ln in panel.ax.get_lines() if ln.get_gid() == "poverty.common.8_30"]
    assert float(lo[-1].get_ydata()[-1]) == pytest.approx(21.3)
    lens = people.panel("three international lines")
    lens_lines = [ln for ln in lens.ax.get_lines()
                  if ln.get_transform() is lens.ax.transData
                  and len(ln.get_xdata())]
    xs = [[int(x) for x in ln.get_xdata()] for ln in lens_lines]
    assert xs and all(max(x) <= 2012 or min(x) >= 2013 for x in xs), xs
    pts = {(int(x), round(float(y), 1)) for ln in lens_lines
           for x, y in zip(ln.get_xdata(), ln.get_ydata())}
    assert (2022, 21.3) in pts


def test_minimum_wage_is_pending_with_its_reason():
    # No statutory national rate exists to convert at PPP (provincial
    # floors), so the common yardstick is a finding, not a gap.
    wage = plate(SLUG, "plate_people").panel("Minimum wage at PPP")
    assert not wage.data_lines()
    assert getattr(wage.ax, "spine_pending", False)
    assert any("provinces and municipalities" in t for t in wage.texts())


def test_demography_uses_published_rates_and_population_for_net_migration():
    vital = by_year("demography/vital_intl.csv")
    assert float(vital[2022]["birth_rate_per_1000"]) < \
        float(vital[2022]["death_rate_per_1000"])
    pop = col("demography/population_intl.csv", "population")
    expected = float(vital[2024]["net_migration"]) / pop[2024] * 1000
    panel = plate(SLUG, "plate_demography").panel("Natural increase")
    assert panel.points("Net migration")[2024] == pytest.approx(expected)


def test_security_series_end_where_harmonised_publishers_end():
    panel = plate(SLUG, "plate_security").panel("Homicide rate")
    assert max(panel.points("UNODC")) == 2020
    assert any("No accessible comparable national police series" in t
               for t in panel.texts())


def test_suicide_and_road_deaths_are_the_who_gho_yardsticks():
    who = by_year("common/who_gho.csv")
    security = plate(SLUG, "plate_security")
    for title, key, column, latest in (
            ("Suicide rate", "security.suicide",
             "suicide_age_std_per_100k", 8.0),
            ("Road traffic", "security.road_deaths",
             "road_deaths_per_100k", 17.5)):
        panel = security.panel(title)
        drawn = common_points(panel, key)
        assert max(drawn) == 2023 == max(who)
        assert drawn[2023] == pytest.approx(float(who[2023][column])) == latest
        assert only_common_lines(panel, key)


def test_mortality_does_not_invent_counts_from_a_crude_rate():
    rate = plate(SLUG, "plate_mortality").panel("Crude death rate")
    assert rate.points("World Bank")[2023] == pytest.approx(7.87)
    excess = plate(SLUG, "plate_mortality").panel("Excess deaths")
    assert not excess.data_lines()
    assert any("death counts" in t for t in excess.texts())


def test_migrant_stock_remains_four_snapshots_without_interpolation():
    stock = col("migration/migrant_stock_intl.csv", "migrant_stock_pct")
    assert set(stock) == {2010, 2015, 2020, 2024}
    panel = plate(SLUG, "plate_migration").panel("Foreign-born share")
    assert set(panel.points("International migrant stock")) == set(stock)
    assert any("never interpolated" in t for t in panel.texts())


@pytest.mark.parametrize("name", plate_names(SLUG))
def test_every_drawn_series_stays_inside_its_panel(name):
    for panel in plate(SLUG, name).panels():
        panel.nothing_is_clipped()
