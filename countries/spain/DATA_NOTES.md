# Spain — data notes

What these sources were like to work with, and the judgement calls a reader
of the plates should not have to reverse-engineer. `SOURCES.yaml` carries
the per-file caveats; this file carries the ones that cross files.
Research pass: 2026-10-22.

---

## The migration chapter's seam is inside the Eurostat series itself

SOURCING_A_COUNTRY §4a warns about splicing two methodologies into one
line. Spain's case needs no splicing by us — **Eurostat's harmonised
series is already spliced at 2021**: `migr_imm1ctz` carries 467,918
immigrations for 2020 and 887,960 for 2021, and the 2021 value is exactly
the INE's EMCR figure. The INE publishes 2021 on BOTH methodologies: the
old Estadística de Migraciones says 528,856, the new Estadística de
Migraciones y Cambios de Residencia says 887,960 — a 68% jump that is
pure methodology, not movement.

So the national pair `migration/migration_flows_from_ine.csv` (EM, to
2021) and `migration/migration_flows_emcr_from_ine.csv` (EMCR, from 2021)
is staged precisely to make that seam visible, and the plate must draw
the Eurostat series with a break marker at 2021 — not let the line climb
smoothly through it. This is Spain's version of the UK's three-regime
problem, with one regime change instead of three.

## The citizenship cut and the birth cut diverge by the naturalisation rate

On 1 January 2025 Spain held 42.2mn Spanish citizens and 6.9mn foreign
citizens, but 39.7mn Spain-born and 9.5mn foreign-born residents. The
~2.5mn gap between the two "foreign" numbers is people who became
Spanish — and `migr_acq` says 252,476 did so in 2024 alone, which is why
the foreign-citizen stock can grow slowly in years of record arrivals.
The three files (stocks on both cuts, acquisitions) are staged so the
plate can show exactly that; §4a's whole discipline applies.

## Recessions: one slump or two, and what the bands claim

The bands in `country.yaml` follow the sign of quarter-on-quarter
seasonally-adjusted real GDP (Eurostat `namq_10_gdp`): negative every
quarter from 2008 Q3 to 2009 Q1, again every quarter from 2011 Q1 to
2013 Q3, and in 2020 Q1–Q2. Between them, 2010 Q1 and Q3 were negative
without two in a row, so 2010 is outside both bands. Some dating runs
the second recession 2011 Q2–2013 Q2; the band runs a quarter longer on
both sides and says so in the yaml comment. The two bands are never to be
merged into one "2008–2013 slump" band: the 2009 Q2–2010 Q4 pause was
real (six positive quarters), even if it never recovered the output lost.

COVID is banded Q1–Q2 2020 only — Spain's rebound started in Q3 — which
is tighter than Canada's whole-2020 band. The depth was worse here than
anywhere in the G20: −17.8% in Q2, because the economy leans on tourism.

## The CPI base moved again — to 2025 — while this file was being written

INE's IPC series IPC290751 is the legally linked national index, and it
is published today in **base 2025** (the base moved 2006 → 2011 → 2016 →
2021 → 2025, the last change landing in early 2026). The linked series
makes levels comparable across the window, but no level in the file is
the index anyone quoted at the time. The rate staged in
`macro/ipc_from_ine.csv` is the year-on-year change of the annual mean
index, which reproduces the official "variación media anual" (2008: 4.08
vs official 4.1; 2024: 2.77 vs 2.8). The HICP is staged beside it and is
a different animal: different basket, different coverage, and 2020 reads
−0.3 on both. Two columns, never spliced.

## Eurostat's harmonised unemployment starts in 2009 for Spain

`une_rt_a` (LFS, 15–74) simply has no ES values for 2006–2008 — the
dimension reaches back to 2003 but the cells are empty. The blanks are
carried as blanks; the INE's EPA annual average covers the whole window
(2006: 8.45) and is the primary series. Where the two overlap they agree
to the tenth (2013: 26.1 on both).

## Three interest rates that are not the policy rate

Spain's policy rate is the ECB's deposit facility rate (with the MRO
beside it, blank before October 2008 because the fixed-rate-tender series
starts there — France's file has the same blanks). Beside it:
`irt_lt_mcby_a`, the Maastricht 10-year benchmark yield (2012: 5.85% —
the euro crisis in one number), and the Banco de España's Euribor-12m and
TEDR on new housing loans, which is what households actually paid. The
TEDR compilation changed with Circular 5/2012 (2014 data onward), so the
pre/post-2014 levels are not strictly one definition.

## Household debt is a stock; doubtful loans are a stock

The Banco de España's credit series are monthly STOCKS in thousands of
euro. The first version of `fetch_bde.py` summed the months — a correct-
looking number twelve times too big (the quarterly-annualisation trap in
monthly clothing). The fetcher now reads December, and the NPL ratio
(doubtful ÷ total, computed and labelled) peaks at 13.6% in December
2013. The BdE API itself: observations arrive **newest-first** with null
holes, the units live only in the `informacion` metadata, it gzips even
when identity encoding is requested, and unknown paths answer with an
HTML 404 page under HTTP 200.

Household debt reads as % of gross disposable income (households + NPISH,
the standard Spanish pairing): the peak is **141% in 2008** on the annual
mean (the research pass said ~138% in 2010, reading the Q4 column — the
plate and this note follow the mean), 75% by 2025.

## The ECM cause names are not a parseable key

The first version of `fetch_ine.py` split the ECM series names at the
first ".", which mangled chapter names ("II.Tumores" → "II") and collapsed
"COVID-19. Virus identificado" with "…no identificado (sospechoso)" into
one key — silently keeping only the identified count. The fetcher now
splits at the dimension boundary (". Total. Todas las edades.") and asserts
both COVID rows exist; it also treats adjacent SERIES_TABLA pages repeating
their boundary rows as overlaps, not collisions. A rerun without the
assert silently drops a cause.

The vital-statistics sidecar dropped its `*_months` coverage columns: the
definitive MNP ends well before the running year, so there is no partial
year to flag and the shared data tests refuse an entirely empty column.

## Two debts, both correct

The fiscal layer is entirely the EDP/Maastricht transmission
(gov_10dd_edpt1, gov_10q_ggdebt): general government, consolidated. 2024
reads 101.4% of GDP — down from 105.3% in 2023 partly because the
denominator was revised up (2024 GDP now €1,598.6bn, a benchmark
revision that also lifted 2024 growth to 3.7%). The Tesoro's "deuda del
Estado" is the STATE only, a materially smaller number, and is routinely
quoted as "Spain's debt"; it is not staged (its site was unreachable this
session) and if added later it goes BESIDE the EDP series, never into it.

## Vital statistics: the last year is missing on purpose

MNP definitive births and deaths run to 2024; 2025 exists only as the
provisional monthly estimates (EMN/EDeS), a different vintage that revises
upward as late registrations arrive. 2025 is blank in
`social/vital_from_ine.csv` rather than provisional — the provisional
series belongs beside it, not in it. ECM (causes of death, by death
certificate) also ends 2024 and lags by about 18 months. Its "Agresiones
(homicidio)" row (324 deaths in 2024) is the death-certificate homicide
count that pairs with the police count the Interior portal could not
serve this session; the two count different populations and disagree in
both directions.

## EPA's 2021 vintage seam

The EPA was reweighted to the 2021 census and its questionnaire
modernised in 2021; INE back-computed the headline rates, so the staged
series is continuous, but a plate that makes too much of a 2021 step in
any EPA breakdown should check the vintage note first.

## The plate spine (2026-10-22): units, populations, judgement calls

Every plate is on the spine (`spine: true`): same slots, units and
reference scales as every other country. What that took for Spain:

**One population, mid-year.** Every rate the plates compute divides a
year's count by INE's Estadística Continua de Población **at 1 July of
the same year** (`social/population.csv`, `population_jul`, ECP320
FK_Periodo 21). That is the population INE divides by for its own tasas
brutas. The old security plate divided by the 1 January level, which runs
about half a year's growth behind (1 Jan 2024: 48,619,695; 1 Jul 2024:
48,821,936). The 1 January level is still what the demography plate
quotes as a level and indexes (2006 = 100).

| panel | count | rate |
|---|---|---|
| demography 3 | MNP births, deaths | per 1,000 |
| demography 4 | births − deaths; Eurostat immigration − emigration | per 1,000 |
| security 1, lens | ECM X85–Y09, suicide, road traffic | per 100,000 |
| mortality 1 | MNP deaths | per 1,000 |
| mortality 3–4 | ECM COVID (identified, suspected), tumours, circulatory | per 100,000 |
| migration 1–2, 4 | Eurostat flows; INE EM 2021; permits, asylum, acquisitions | per 1,000 |

Spot check, pinned in the tests: 324 homicides in 2024 ÷ 48,821,936 ×
100,000 = 0.664. The World Bank's mid-year population (48,848,840 for
2024) agrees with the ECP to 0.06%.

**Homicide** is computed, not taken from an INE published rate: INE's
tasas por causa are not staged, and the computed rate on INE's own
denominator reproduces them. UNODC's harmonised series rides beside it.
Suicide and road deaths in slots 2–3 are now the WHO's own estimates
alone (see "Common yardsticks" below); INE's crude rates are drawn in the
lens.

**Excess deaths** are drawn from 2015, the first baseline year, rather
than across the whole window: a bar for 2008 against a 2015–19 baseline
measures ageing, not excess. Not age-standardised, and the panel says so.

**Trade** slot 1 is P6 and P7 ÷ nominal GDP, all Eurostat national
accounts, same year (2024: 37.2% and 32.9%; the World Bank's 37.1% and
32.9% agree). Openness (their sum) moved from its own panel into the note.
The balance carries the goods (P61−P71) and services (P62−P72) balances
as lines: the surplus is a services surplus over a goods deficit every
year of the window. Destinations and products are **customs goods**,
Eurostat Comext DS-045409 on the community concept — a different basis
from the national accounts above them, and the panels say so.

**Markets.** The euro index is US$ per euro rebased to 2006 = 100 (it
already rises when the euro strengthens, so it is not inverted). The
IBEX is converted to US$ at the **year-end** ECB rate (it is a year-end
close) and rebased; the S&P 500 beside it is also a price index.

**Minimum wage** (superseded 2026-12-07: now at PPP, see "Common
yardsticks"). Eurostat's earn_mw_cur, the rate in force on 1 July,
€ per month on a twelve-month basis (the SMI is paid in fourteen: 2024
€1,134 × 14 ÷ 12 = €1,323), times the year's average ECB US$ rate. July,
not January, because the decree is usually approved in February and
back-dated: January still shows the old rate in 2022 and 2023.

**Household debt** on the spine is BIS total credit, % of GDP, Q4 (85.0%
in 2009, 42.9% in 2025). The Banco de España's own measure, % of gross
disposable income (141% in 2008), is in the note; the two have different
denominators and are not drawn on one axis. The € loan stock is no longer
drawn.

**Gini** (superseded 2026-12-07: the slot now draws PIP's Gini only, see
"Common yardsticks"). Eurostat's ilc_di12 for Spain starts in 2014 (re-checked against
the live API); the World Bank's EU-SILC-derived line covers 2006–2023.
The axis is no longer inverted.

**Corruption Perceptions Index**, 2012–2025 from TI's CPI 2025 results
spreadsheet (55 in 2025, the lowest on the current method). The 0–10
scores before 2012 are not drawn: TI says they are not comparable.

**COFOG zero-fill, fixed.** `fetch_eurostat.py` built defence + public
order and "other" with `.get(y, 0)`, so a division Eurostat had not yet
published would have become a zero inside a sum. It now sums only years
where every part is published. Re-run from cache: every sidecar is
byte-identical, so no published number moved.

## Poverty at the atlas's common line (World Bank PIP, 2026-12-07)

The spine's people.poverty slot is one absolute line for every country:
the share of people below US$15 a day per person in 2021 PPP, with the
World Bank's US$8.30 line beside it (PLATE_SPINE.md, "people"). It is read
from the World Bank Poverty and Inequality Platform at the pinned release
`20260922_2021_01_02_PROD` by `fetch/fetch_pip.py` into
`data/social/poverty_pip_from_wb.csv`, reviewed and promoted unchanged to
`data/social/poverty_pip.csv`.

- **Survey and welfare.** PIP reads the EU-SILC microdata (INE's ECV),
  national coverage, disposable income per person.
- **Year.** PIP's year is the income reference year, the ECV wave minus
  one: PIP 2023 is the 2024 wave. Eurostat's at-risk-of-poverty rate
  (ilc_li02) is labelled by wave year, one more reason the two are never
  joined. The US$8.30 values PIP returns equal `wb_830` in `poverty.csv`
  year for year (the WDI republication uses the same year labels).
- **Break.** PIP opens a new comparability spell at 2007; the panel
  starts a new segment there, so 2006 stands alone.
- **Values.** Below US$15: 5.9% in 2008, 11.2% at the 2013 peak, 6.2% in
  2023; below US$8.30: 2.3% in 2023. The relative AROP rate stayed near
  20% throughout: the absolute line moves with the slump, the relative
  one barely does.
- **The national measure** (AROP, 60% of the median) moved to
  people.lens. The lens it displaced, people in work from the EPA, is no
  longer drawn; `macro/employment.csv` still feeds the chapter's
  Employment stat. `wb_830` in `poverty.csv` feeds nothing on the plate
  and stays as the WDI cross-check.

## Common yardsticks (2026-12-07)

Six spine slots now draw one harmonised publisher for every country and
nothing else (PLATE_SPINE.md, "Common yardsticks"; the line, legend and
source note come from `core/spine.py` `COMMON`). Inputs are fetched into
`data/common/` sidecars and promoted unchanged.

| slot | draws | latest |
|---|---|---|
| economy.gdp_per_person | IMF WEO PPPPC, current international $, `common/imf_ppp.csv` | 57,282 in 2025 (32,554 in 2006) |
| people.gini | PIP Gini × 100, same EU-SILC rows as the poverty panel, `social/poverty_pip.csv` `gini` | 33.4 in 2023; peak 36.2 in 2013 and 2015 |
| people.minimum_wage | SMI ÷ IMF WEO PPPEX | 2,313 international $ a month in 2025 (916 in 2006) |
| credit.npl | IMF FSI via WDI FB.AST.NPER.ZS, `common/wb_npl.csv` | 2.58% in 2025; peak 7.12% in 2013; series starts 2012 |
| security.suicide | WHO GHO MH_12, age-standardised, `common/who_gho.csv` | 7.1 per 100,000 in 2023 |
| security.road_deaths | WHO GHO RS_198, estimated rate, `common/who_gho.csv` | 3.9 per 100,000 in 2023 (9.5 in 2006) |

**Minimum wage, exactly.** Series: `social/minimum_wage.csv`
`eur_month_jul` (Eurostat earn_mw_cur, rate in force on 1 July). Eurostat
already quotes the SMI on a twelve-month basis — the BOE's monthly figure
is paid fourteen times a year, so Eurostat's value is BOE × 14 ÷ 12 (2025:
€1,184 × 14 ÷ 12 = €1,381) — which *is* the year's pay ÷ 12; no further
factor is applied. Hours do not enter: the SMI is a monthly rate for the
full-time (40-hour) week. July is the year's own decree, back-dated to
1 January, so it is the rate paid all year. Each year is divided by that
year's PPPEX (euro per international $): 2025, 1,381 ÷ 0.597 = 2,313.
2026 (€1,425) has no actual PPP rate (IMF years after 2025 are
projections) and is not drawn. The 2019 step (+22% in one decree) shows
as the jump from 1,359 to 1,738.

**What moved or was dropped.**
- GDP per person in current US$ (World Bank, `macro/gdp.csv`
  `gdp_per_capita_usd`): no longer drawn; still the world card's US$
  figure. The page headline now quotes the PPP series.
- Eurostat's EU-SILC Gini and the World Bank's WDI Gini
  (`social/gini.csv`): no longer drawn.
- SMI in US$ at the ECB rate: dropped; the people card now quotes the
  PPP figure.
- Banco de España doubtful-loan ratio (`credit/npl.csv`, 13.6% at the
  December 2013 peak, all resident-sector credit): no longer drawn; the
  FSI ratio is narrower (deposit takers' gross loans) and lower. The
  credit card now quotes the FSI ratio. The credit lens (BIS debt
  service) is unchanged.
- INE death-certificate suicide and road-death rates (crude, over the
  mid-year ECP) left slots 2–3 and remain in the security lens, now
  titled as death-certificate crude rates. The WHO columns of
  `social/security.csv` (World Bank republication) are no longer drawn.

**Pending.** None: all six slots are filled for Spain.

**Fiscal perimeter audit.** All four fiscal slots draw general
government (Eurostat EDP / gov_10a_main, S13, Maastricht): revenue and
expenditure (TR, TE), net lending (B9) with the computed primary balance,
gross debt (GD, consolidated) and interest paid (D41PAY). No central-
government line is drawn; the Tesoro's state-only debt is named in a
footnote only.

## What is not here yet

Crime as the police record it (Interior portal walled — see HANDOFF),
IGAE/Tesoro national fiscal series (unreachable; the EDP fallback is in
use and is the same aggregate Spain transmits), DataComex's
national-concept customs totals (no machine endpoint; Comext carries the
same declarations and is drawn), and TI's pre-2012 scores (not
comparable). All are in the pending block of `SOURCES.yaml` or the
HANDOFF.
