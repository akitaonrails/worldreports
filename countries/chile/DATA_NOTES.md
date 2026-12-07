# Chile — data notes

Phase A record: what is in `data/`, what was converted to get there, which
denominator each rate uses, where the seams are, and what is deliberately
not drawn. `DISCOVERY.md` is the route log; `SOURCES.yaml` is the
per-file provenance and the pending list.

Currency: **CLP**. No redenomination inside the window (the 1975 change
is thirty years before it), but the peso is quoted in units, not
thousands, in every staged file, and the exchange rate moved from 530 to
951 per US$ — so no nominal peso level is comparable across this window
and none is plotted as one.

`last_full_year: 2025`. INE's September 2026 bulletin is out, the BIS
policy rate has 201 trading days for 2026, household credit has one 2026
quarter with no Q4, and DEIS's 2026 rows carry zeroes for weeks that have
not happened. 2025 is the last year whose annual totals are complete in
every staged source.

---

## 1. What is staged

| Chapter | File | Coverage | Publisher |
|---|---|---|---|
| economy | `macro/economy.csv` | 2006-2025 | World Bank WDI |
| economy / markets | `macro/fx.csv` | 2006-2025 | World Bank (BCCh series) |
| world | `world/world.csv` | 2006-2025 | WB, UNDP, TI |
| fiscal | `fiscal/fiscal.csv` | 2006-2025 | IMF WEO + Fiscal Monitor |
| fiscal | `fiscal/tax.csv` | 2006-2024 | World Bank |
| spending | `spending/cofog.csv` | **2018-2024** | OECD table 11 |
| spending | `spending/public_investment.csv` | **2007-2012** | OECD NAAG |
| trade | `trade/trade.csv` | 2006-2025 | World Bank |
| trade | `trade/partners_2024.csv` | 2024 only | UN Comtrade (Aduanas) |
| markets | `markets/policy_rate.csv` | 2006-2026 | BIS (BCCh series) |
| credit | `credit/household_credit.csv` | 2006-2026 | BIS |
| people | `people/gini.csv` | 9 survey years | World Bank (CASEN); not drawn since 2026-12-07 |
| people | `people/poverty.csv` | 9 survey years | World Bank (CASEN, PIP) |
| people | `people/poverty_pip.csv` | 9 survey years | World Bank PIP (CASEN), US$15 and US$8.30, Gini |
| people | `people/minimum_wage.csv` | 2006-2025 | **Ley Chile (BCN)**, the IMM statutes; year's pay computed |
| people | `people/minimum_wage_levels.csv` | 2005-2026 changes | **Ley Chile (BCN)**, one row per reajuste |
| common | `common/imf_ppp.csv` | 2006-2025 | IMF WEO (PPPPC, PPPEX) |
| common | `common/wb_npl.csv` | 2006-2025 | IMF FSI via World Bank |
| common | `common/who_gho.csv` | 2006-2023 | WHO GHO (MH_12, RS_198) |
| demography | `demography/demography.csv` | 2006-2025 | World Bank (UN WPP/INE) |
| mortality | `mortality/mortality.csv` | **2010-2025** | **MINSAL/DEIS** + WB |
| security | `security/security.csv` | 2006-2023 | World Bank (UNODC/WHO) |
| migration | `migration/migration.csv` | 2006-2025 | World Bank (UN) |

`mortality/mortality.csv` is `official: true`: MINSAL publishes the
death counts. So are the two minimum-wage files, read from the statutes
the Congress publishes through the BCN (a legal text, not a statistical
series). Everything else is a harmoniser's republication and is
flagged accordingly, even where the underlying series is Chilean.

---

## 2. Conversions and derivations

Every arithmetic step is named here, and each is in the file as a column
rather than applied silently at draw time.

- **`world/world.csv: gdp_usd_bn`, `reserves_usd_bn`** — US$ divided by
  1e9, one decimal. The source is in dollars, not thousands or millions.
- **`trade/trade.csv: trade_balance_pct_gdp`** — exports minus imports,
  both already % of GDP, two decimals. No other series is touched.
- **`demography/demography.csv: natural_increase_per_1000`** — crude
  birth rate minus crude death rate, both World Bank, per 1,000.
- **`mortality/mortality.csv: crude_death_rate_national`** — DEIS deaths
  ÷ DEIS-embedded population × 1,000. `crude_death_rate_wb` is the World
  Bank's own rate on the UN denominator, not this calculation repeated on
  another population.
- **`mortality/mortality.csv: excess_deaths_pct_vs_2015_2019`** — the
  mean of 2015-2019 registered deaths is 105,681; each year from 2020 is
  expressed as a percentage above or below it. Blank before 2020 by
  construction, because a baseline cannot contain its own comparison
  years. The 2015-2019 window is the spine's convention, not Chile's.
- **`migration/migration.csv: net_migration_per_1000`** — the UN net
  migration count ÷ World Bank population × 1,000.
- **`migration/migration.csv: foreign_born_share_pct`** — UN migrant
  stock ÷ population × 100. Only the five stock years carry it.
- **`markets/policy_rate.csv: policy_rate_pct`** — the mean of the daily
  policy target published in the year, not the year-end value, so that it
  is the same kind of number as the annual CPI it is drawn against.
  `days_observed` says how many daily points the mean rests on.

The `#` comment block at the top of each CSV carries the caveat that does
not fit in a YAML note; `core.plotting.read_table` skips those lines and
`core.plotting.comments` reads them back.

---

## 3. Denominators

Two population series, never mixed:

- **UN WPP / World Bank** (`demography/demography.csv: population`) —
  2006: 16,509,195; 2019: 19,197,744; 2025: 19,859,921. Denominator of
  the World Bank rates and of the migration per-1,000 figures.
- **INE projection as embedded in DEIS** (`mortality/mortality.csv:
  population`) — 2010: 17,063,927; 2019: 19,107,216; 2025: 20,206,953.
  Denominator of the national crude death rate, so the count and the
  denominator come from the same publisher and the same vintage.

They differ by up to about 0.5% and in opposite directions across the
window (DEIS is lower in 2019, higher in 2025), which is what a national
projection and a UN revision do. Neither is wrong; a rate that mixed them
would be.

Per-100,000 rates in `security/security.csv` are the publishers' own
rates, not recomputed counts: UNODC and WHO publish rates on the same
population basis they publish the counts on, and recomputing them on
another denominator would silently disagree with the source.

---

## 4. Seams and breaks

- **CPI base.** 2018 = 100 up to the 2023 rebasing, 2023 = 100 after it.
  The staged column is the annual percentage change (a chain), so it does
  not carry the seam. A future national index level would.
- **CASEN.** Biennial and rebased twice. The Gini and the national
  poverty rate are drawn as observations, never interpolated, and the
  poverty line change is a note on the panel (the national rate is now
  the people lens).
- **Poverty at the common line (2026-12-07).** The people.poverty slot is
  the atlas's one absolute line (PLATE_SPINE.md, "people"): % of people
  below US$15 a day per person in 2021 PPP, with US$8.30 beside it, from
  the World Bank PIP at release 20260922_2021_01_02_PROD
  (`people/poverty_pip.csv`, `fetch/fetch_pip.py`). PIP reads CASEN at
  national coverage on income; all nine surveys 2006-2024 are one PIP
  comparability spell, so the shared helper joins them with a line and
  marks each survey year; it never fills a year between surveys. 2024:
  22.3% below US$15, 4.5% below US$8.30 (2006: 63.1% and 32.0%). Chile's
  national line measures a different basket and moved to the lens
  (slot 4, which was empty), drawn as markers with its rebasing footer;
  its last reading is 2022 (6.5%).
- **COFOG.** Starts 2018: that is when Chile began reporting the table to
  the OECD. 2006-2017 are blank. A spine panel spanning 2006-2026 will
  show an eight-year line inside a twenty-one-year axis, and the
  subtitle has to say so — this is the largest single hole in the
  country's canonical set.
- **Government GFCF.** The OECD series stops at 2012 for Chile (the
  series was discontinued). Blank after, not continued from another
  source on another basis.
- **WHO series.** The World Bank's copies in `security.csv` end 2021
  (suicide) and 2019 (road deaths); carried forward they would draw a flat
  line that no publisher stands behind. Since 2026-12-07 the plate reads
  the WHO's own GHO series instead (`common/who_gho.csv`, to 2023).
- **UNDP HDI.** One vintage (HDR 2025), recomputed across the whole
  history each report. Never mix vintages: a step between report years is
  methodology.
- **TI CPI.** 2012 method throughout (the workbook's historical sheet
  starts at 2012), so no ×10 seam appears. TI changes its source mix year
  to year; the series is drawn as published.
- **UN migrant stock.** Five-year grid. It is a step series and is drawn
  as points, not an annual line.
- **Ñuble.** Split from Biobío in 2018; national totals unaffected, any
  regional cut is a different map.
- **Fiscal perimeter.** The staged series is general government. The
  central-government structural-balance rule the Chilean budget is
  actually written against is a narrower perimeter, published by Dipres,
  and is pending.

---

## 5. Choices worth arguing with

**Why the harmonised layer carries most of the country.** Every Chilean
publisher except MINSAL answered this network with a web page, a login or
a bot wall (`DISCOVERY.md` §1; `SOURCES.yaml` `meta.pending`). The
alternative was to publish nothing, which the repository's rules do not
allow either. So the canonical slots use the harmonised series, each note
names whose national series it is republishing, and the national line
joins it when the publisher's own route answers. That is a decision about
this network on this date, not a claim that Chile does not publish.

**Why the national fiscal series is not approximated.** Dipres' numbers
are the ones Chileans argue about, and the general-government series
differs from them by perimeter (and, in the structural-balance rule, by
cyclical adjustment). A "close enough" central-government line would be
the most plausible-looking wrong chart in this country. It stays pending.

**How the minimum wage was filled.** The October pass left it pending
because no machine-readable series answered and the values would not be
transcribed from memory. The December pass took the route it named: every
reajuste law since 2005 is fetched from the BCN's XML service and the
amount cited for each date is checked against the law's text
(`fetch/fetch_leychile.py`); see "Common yardsticks" below.

**Why the trade partner snapshot is one year.** Comtrade's free preview
is capped at recent periods. A single well-labelled year in a lens slot
is honest; a stitched "top partner over time" from mixed vintages is not.

**Why `mortality` is a national file with a harmonised column.** The
chapter's first panel is the national death count — that is what MINSAL
publishes and it is `official: true`. The World Bank rate sits beside it
in its own column because the atlas's other countries are on the
harmonised basis and the comparison viewer needs them to register. Two
columns, two denominators, both labelled on the panel.

---

## 6. Checks that were run

- **WEO vs Fiscal Monitor balance**: worst disagreement across 2006-2025
  is 0.05 percentage points, asserted by the fetcher before the file is
  written. Two vintages of one number in one file would be a splice.
- **COFOG divisions vs total**: the ten divisions sum to the published
  total within 0.15 points of GDP in every year, asserted by the fetcher.
- **DEIS annual totals**: 2019 = 109,324, 2021 = 137,267, 2024 = 126,322
  deaths, pinned in the fetcher; 16 regions asserted; the running year is
  dropped by requiring 52+ weeks and non-zero late weeks.
- **DEIS population**: within 18-21 million and consistent with the World
  Bank series to 0.5%.
- **Comtrade**: China is the top destination, 177 partners, partner rows
  cover 100.00% of the US$ 98.9bn world total.
- **Harmonised spot values**: twenty pinned values (2019 GDP, 2020
  unemployment, 2022 inflation, 2021 debt, 2019 homicide, 2023 HDI, 2020
  policy rate, 2019 household credit, 2022 COFOG health, and others) read
  off the publishers on 2026-10-25.
- **Second source for the headline level**: the World Bank's GDP for 2019
  (US$ 278.3bn) and 2024 (US$ 329.3bn) agrees with the IMF's NGDPD
  (278.06 and 329.20) to within 0.1%, so the staged dollar level is not a
  unit error.
- **Determinism**: all twenty sidecars re-fetched warm are byte-identical;
  a cold cache with the network refused exits non-zero and writes
  nothing.
- **Gate**: `tests/test_sources.py` and `tests/test_data.py` for Chile —
  17 passed.

---

## 7. What is not drawn, and why

Eleven pending series are listed in `SOURCES.yaml` `meta.pending` with
their exact endpoints and failures. On the spine they cost three slots:

- markets slot 2 (10-year yield) — BCCh token, no BIS benchmark for Chile.
- markets slot 4 (equity index) — Bolsa de Santiago captcha, no Yahoo
  symbol, stooq challenge.
- mortality slot 3 (COVID-19 deaths) — no cause column anywhere
  retrievable.

The spending chapter's slot 1 will be short (2018-2024) and slot 4 short
(2007-2012) for the reasons in §4. Everything else on the spine is
filled.

---

## 7. What the plates draw, slot by slot

Phase B maps every staged file onto the spine. The slot each one claims,
and the conversions done at draw time (all of them on `core/rates.py`, none
of them arithmetic invented in `plates.py`):

| topic | slot | drawn from | conversion |
|---|---|---|---|
| economy | 1 growth | `macro/economy.csv: real_growth_pct` | none; bars, recession bands |
| economy | 2 GDP per person | `common/imf_ppp.csv: gdp_per_person_ppp_intl` | common yardstick, IMF WEO PPP; log axis, shared ladder |
| economy | 3 inflation | `macro/economy.csv: inflation_pct` | none |
| economy | 4 unemployment | `macro/economy.csv: unemployment_pct` | none; ILO modelled, labelled |
| fiscal | 1 revenue/expenditure | `fiscal/fiscal.csv` | none |
| fiscal | 2 balance | `fiscal/fiscal.csv` balance + primary | none, two series |
| fiscal | 3 debt | `fiscal/fiscal.csv: debt_pct_gdp` | none |
| fiscal | 4 interest | — | **pending**: DataMapper has no GG interest code; Dipres is HTML |
| spending | 1 by function | `spending/cofog.csv` | seven groups; defence and public order stay separate `stackplot` layers, environment+housing+recreation are the spine's "other" |
| spending | 2 social vs rest | `spending/cofog.csv` | rest = total − social protection, same file |
| spending | 3 investment | `macro/economy.csv: gfcf_pct_gdp` | none |
| spending | 4 public investment | `spending/public_investment.csv` | none; 2007-2012 only |
| trade | 1 exports/imports | `trade/trade.csv` | none |
| trade | 2 balance | `trade/trade.csv: trade_balance_pct_gdp` | already derived in the file (exports − imports) |
| trade | 3 destinations | — | **pending**: one-year customs snapshot only |
| trade | 4 lens | `trade/partners_2024.csv` | shares as published; top ten bars, one year |
| markets | 1 policy vs CPI | `markets/policy_rate.csv` + `macro/economy.csv` | none (both annual means) |
| markets | 2 10-year yield | — | **pending**: BCCh token; no BIS benchmark |
| markets | 3 currency | `macro/fx.csv: clp_per_usd` | `ctx.fx_index` — 2006 = 100, inverted so up = stronger; 2025 = 55.7 |
| markets | 4 equities | — | **pending**: Bolsa captcha, no Yahoo/stooq series |
| credit | 1 household debt | `credit/household_credit.csv: hh_debt_pct_gdp_q4` | the Q4 stock, never the annual mean; 2026 has no Q4 and is not drawn |
| credit | 2 lending rate | — | **pending**: CMF HTML/403 |
| credit | 3 NPL | `common/wb_npl.csv: npl_pct_of_loans` | common yardstick, IMF FSI via the WDI |
| people | 1 Gini | `people/poverty_pip.csv: gini` | common yardstick, PIP on the nine CASEN surveys, one spell |
| people | 2 poverty | `people/poverty_pip.csv` | the common panel: PIP US$15 and US$8.30, survey years of one spell |
| people | 4 lens | `people/poverty.csv: poverty_national_pct` | markers only; Chile's national line, rebased 2013 and 2017 |
| people | 3 minimum wage | `people/minimum_wage.csv: monthly_clp` ÷ `common/imf_ppp.csv: ppp_lcu_per_intl` | `spine.to_ppp`; year's statutory pay ÷ 12 |
| world | 1 GDP | `world/world.csv: gdp_usd_bn` | none, log |
| world | 2 HDI | `world/world.csv: hdi` | none; stops 2023 |
| world | 3 CPI | `world/world.csv: cpi_score` | none; starts 2012 |
| world | 4 reserves | `world/world.csv: reserves_usd_bn` | none, log |
| demography | 1 population | `demography/demography.csv: population` | `ctx.index_2006`; 2025 = 120.3 |
| demography | 2 fertility | `demography/demography.csv: fertility` | none; 2.1 reference line |
| demography | 3 birth/death | `demography/demography.csv` | none, two published rates |
| demography | 4 natural/migration | `demography/demography.csv` + `migration/migration.csv` | none; both already per 1,000 on the UN population |
| security | 1 homicide | `security/security.csv: homicide_per_100k` | published rate used as published |
| security | 2 suicide | `common/who_gho.csv: suicide_age_std_per_100k` | common yardstick, WHO GHO MH_12 |
| security | 3 road deaths | `common/who_gho.csv: road_deaths_per_100k` | common yardstick, WHO GHO RS_198 |
| mortality | 1 death rate | `mortality/mortality.csv` national + WB | national = deaths ÷ DEIS population × 1,000 (in the file); WB = its own published rate on the UN population. Two lines, never one |
| mortality | 2 excess deaths | `mortality/mortality.csv` | in the file: (deaths ÷ mean 2015-2019 − 1) × 100; baseline 105,681 |
| mortality | 3 COVID | — | **pending**: no cause column anywhere retrievable |
| mortality | 4 lens | `mortality/mortality.csv: deaths` | the count itself, with the 2015-2019 mean as a dashed reference |
| migration | 1 flows | — | **pending**: SERMIG permits, not arrivals/departures |
| migration | 2 net | `migration/migration.csv: net_migration_per_1000` | none (count ÷ UN population × 1,000 in the file) |
| migration | 3 foreign-born | `migration/migration.csv` share | markers only, five-year UN stock |
| migration | 4 lens | `migration/migration.csv: net_migration` | persons a year, own scale |

No canonical y-scale is set in country code, and no staged value leaves the
shared range in `core/spine.py`: the widest reading of each slot is
growth 11.34 / −6.14, expenditure 33.60, fiscal balance 8.00, debt 41.8,
COFOG total 34.09, investment 26.88, exports 45.13, trade balance 14.02,
the policy rate's 2023 mean 10.50, household debt 48.3, NPL 2.88, Gini
47.7, poverty at US$15 63.1, GDP per person at PPP 35,791, minimum wage at
PPP 1,103, GDP US$357.4bn, HDI 0.878, reserves US$51.3bn, population 120.3
index, homicide 6.80, suicide 12.6, road deaths 18.6, death rate 6.98, excess deaths 29.9, foreign-born
7.78.

### Lens choices

Four lenses carry a story the canonical slots cannot:

- **Trade** — the 2024 goods snapshot: China takes 37.8% of a US$98.9bn
  total, more than the next two together. It is one year, labelled, and is
  not the annual series slot 3 would need.
- **Mortality** — the death count itself against its 2015-2019 mean, so a
  reader can see the 31,586 deaths of 2021 above the baseline rather than
  only the percentage.
- **Migration** — persons a year, because "12.6 per 1,000" hides that the
  2018 wave was 237,807 people and that 2020's collapse was a measurement
  artefact as much as a border closure.
- **People** — poverty on Chile's own national line (CASEN via World Bank
  SI.POV.NAHC), markers only, 28.7% in 2006 to 6.5% in 2022. It answers a
  different question from the common US$15 line in slot 2 and is kept
  apart from it; there is no 2024 national reading yet.

Credit and security have no lens: nothing staged answers a fourth question
there, and the panel is hidden rather than filled with a duplicate line.

### Bands and events

The two recession bands in `country.yaml` are exactly the years of negative
real growth in `macro/economy.csv` (2009, 2020); a country test recomputes
the list from the CSV, so a refetch that adds a contraction fails the
build. Bands are drawn on every time-series panel and named only on the
first, at a height each panel's own scale leaves empty (the 2009 name above
a long Spanish title collided otherwise).

Three events come from `events.py` and nothing else is annotated: the
October 2019 *estallido social* on the unemployment panel (it moved
there from GDP per person on 2026-12-07, when that slot became a common
yardstick that carries nothing else), the 2011 copper peak on trade, and the 2022-23 tightening on
the policy-rate panel.

## 8. Still not drawn, and why

Seven canonical slots and four national lines stay visibly pending; each
carries its route result on the panel and a full entry in `SOURCES.yaml`
`meta.pending` and `ui.json` `unavailable`:

- markets slot 2 (10-year yield) — BCCh token; no BIS benchmark for Chile.
- markets slot 4 (equity index) — Bolsa de Santiago captcha, no Yahoo
  symbol, stooq challenge.
- fiscal slot 4 (interest paid) — no general-government interest indicator
  on DataMapper; Dipres is HTML behind article pages.
- credit slot 2 (lending rate) — CMF HTML/403. (Slot 3, NPL, is filled
  by the common IMF FSI ratio since 2026-12-07.)
- mortality slot 3 (COVID-19 deaths) — no cause column anywhere
  retrievable.
- trade slot 3 (annual destinations) — customs HTML; Comtrade's free
  preview is one period.
- migration slot 1 (gross flows) — SERMIG permits, not arrivals and
  departures.

Two national lines are pending rather than approximated: INE's own CPI and
labour-force survey (the World Bank's republication is drawn and labelled),
and the Carabineros/PDI and Fiscalía homicide count (UNODC's compromise
series is drawn and labelled). The spending plate's slot 1 is short
(2018-2024) and slot 4 short (2007-2012) for the reasons in §4; both
panels name their window.

## Common yardsticks (2026-12-07)

Six slots now draw one publisher for every country (PLATE_SPINE.md,
"Common yardsticks") through `core.plotting.common_line`/`common_gini`,
and carry nothing else: no country note, footer or second line.

| slot | now draws | latest | before |
|---|---|---|---|
| economy.gdp_per_person | IMF WEO PPPPC, current international $ (`common/imf_ppp.csv`) | 35,791 (2025); 16,237 in 2006 | World Bank current US$ (17,995 in 2025), now only the headline card |
| people.gini | PIP Gini × 100 on the same CASEN rows as poverty (`people/poverty_pip.csv`) | 43.0 (2024); 47.0 in 2020 | the WDI copy of the same PIP number, as markers; `gini.csv` no longer drawn |
| people.minimum_wage | statutory IMM, year's pay ÷ 12, ÷ IMF PPPEX | 1,103 intl $ a month (2025); 427 in 2006 | pending |
| credit.npl | IMF FSI via WDI FB.AST.NPER.ZS (`common/wb_npl.csv`) | 2.40% (2025); 2.88% peak in 2009; 0.75% in 2006 | pending |
| security.suicide | WHO GHO MH_12, age-standardised (`common/who_gho.csv`) | 9.1 (2023); 12.6 peak in 2009, 7.5 low in 2021 | the World Bank's copy, to 2021 |
| security.road_deaths | WHO GHO RS_198, estimate (`common/who_gho.csv`) | 10.5 (2023); 18.6 in 2006, 9.0 low in 2020 | the World Bank's copy, to 2019 |

**The minimum-wage conversion, exactly.** Series: the Ingreso Mínimo
Mensual for workers aged 18 to 65 (not the under-18/over-65 rate, not the
rate for non-remunerational purposes), one row per change in
`people/minimum_wage_levels.csv`, each citing its law; 28 of the 32 amounts
are printed in the cited law and `fetch/fetch_leychile.py` fails if one is
not. The other four: March 2020 (320,500, Ley 21.112's GDP formula — no
statute prints it; derived exactly from the OECD's 2020 annual total of
3,831,000 less the statutory levels on either side), January 2022 and
January 2023 (350,000 and 410,000, conditional raises in 21.360 and 21.456
whose conditions were met; the next law's subsidy band confirms each), and
January 2025 (510,636, the CPI indexation under 21.578, from the Ministerio
del Trabajo's announcement of Ley 21.751). Two conditional raises were not
triggered (145,000 in January 2008; 470,000 in January 2024).

- Year's pay = the sum of the twelve levels in force on the first of each
  month (`year_pay_clp`). Payments a year: 12. Chile has no statutory 13th
  salary: the gratificación legal (Código del Trabajo arts. 46-52) is a
  profit share owed only by firms with profits, and the Dirección del
  Trabajo rules it cannot be used to reach the minimum; private-sector
  aguinaldos are voluntary.
- Monthly = year's pay ÷ 12 (`monthly_clp`). No hours conversion: the IMM
  is a monthly amount for the ordinary full-time week (45 hours, 44 from
  April 2024 under Ley 21.561).
- PPP: `spine.to_ppp(monthly_clp, ppp_lcu_per_intl)`, the IMF WEO PPPEX of
  the same year; 2026 is not drawn (no PPPEX after 2025; the 2026 year is
  also unfinished). No year dropped within 2006-2025; maximum 1,103, inside
  the shared 0-3,000 scale.
- The December level (`december_level_clp`) is kept for reference only. It
  would overstate a year with a mid-year rise: 2025 December 529,000
  against 522,879 a month over the year; 2023 460,000 against 436,667.
- 2025 by hand: 4 × 510,636 + 8 × 529,000 = 6,274,544; ÷ 12 = 522,879;
  ÷ 474.08 = 1,102.9 international dollars.
- The OECD's MW_CURP annual totals (now answering for Chile; they did not
  on 2026-10-25) match the statutes in 2006-2013 and 2016-2021, are a
  month off in 2014-2015 (Ley 20.763's July 2014 rise counted from August)
  and are stale for 2022-2025 (2023 = 410,000 × 12). They are a cross-check
  in the fetcher, not the series.

**What moved.** Nothing moved to a lens: the people lens stays Chile's
national poverty line, and credit and security still have no lens. Dropped
from the plates (files and manifest entries kept): `world.csv`
`gdp_per_person_usd` on the economy plate, `people/gini.csv`, and
`security.csv` `suicide_per_100k` and `road_deaths_per_100k`. The
estallido mark moved to the unemployment panel.

**Pending.** No new pending slot. Two pending slots were filled (minimum
wage, NPL); the CMF lending rate stays pending.

**Fiscal audit.** All three drawn fiscal slots are general government on
the IMF's calendar-year basis (`fiscal/fiscal.csv`: Fiscal Monitor revenue,
expenditure and primary balance; WEO overall balance and gross debt);
interest stays pending (no general-government interest series on any
reached route). No central-government line is drawn.
