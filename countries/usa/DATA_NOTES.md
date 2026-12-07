# Migration

The Census Population Estimates Program publishes net international migration
but explicitly does not publish its gross components separately. The gross-flow
slot therefore remains pending; DHS admissions, visas, removals and encounters
are incompatible legal or enforcement events and are not substituted. The net
line is the committed one-vintage PEP rate. Stock and the citizenship lens use
the ACS B05002 universe and denominator; 2020 remains missing because the
standard ACS 1-year estimates were not released.

# Poverty at the common line

The people.poverty panel is the atlas's common line (PLATE_SPINE.md,
people): the share of people below US$15 and US$8.30 a day, 2021 PPP, per
person, from the World Bank PIP at the pinned release in `core/spine.py`,
fetched by `fetch/fetch_pip.py` into `social/poverty_pip_from_wb.csv` and
promoted to `social/poverty_pip.csv` after review. PIP reads the CPS ASEC
through the Luxembourg Income Study (CPS-ASEC-LIS), national coverage,
disposable household income per person, one comparability spell from 2002;
every year 2006-2024 has a survey. 2024: 3.4% below US$15, 1.8% below
US$8.30. The US$8.30 values equal the older WDI copy in
`social/poverty_intl.csv` year by year; that file now feeds no plate.

The Census official (OPM, pre-tax money income against the 1963 threshold)
and supplemental (SPM, from 2009) measures are national definitions, not
the common line. They moved to the lens, "poverty on the Census
definitions", for all people (solid) and under-18s (dashed), each measure
its own line; the OPM is never extended or spliced into the SPM, and
neither is joined to the PIP series.

# Common yardsticks (2026-12-07)

Six canonical slots now draw one publisher's series for every country
(PLATE_SPINE.md, "Common yardsticks") and nothing else:

- **economy.gdp_per_person**: IMF WEO GDP per person at PPP (PPPPC,
  `common/imf_ppp.csv`), current international dollars, 2006-2025
  (2025 may be an IMF estimate; projections dropped). 90,267 in 2025.
  The World Bank current-US$ line and BEA's note are no longer drawn;
  for the United States the PPP and market-rate figures differ only by
  the small WB/IMF/BEA source differences, since the PPP rate is 1.
- **people.gini**: the World Bank PIP Gini on the same CPS-ASEC-LIS rows
  as the poverty panel (`social/poverty_pip.csv`, `gini`), disposable
  income per person, 41.8 in 2024. The Census H-4 money-income Gini
  (three method segments, `social/gini.csv`) and the WDI Gini copy are
  no longer drawn.
- **people.minimum_wage**: the federal FLSA minimum
  (`social/minimum_wage.csv`). Year's pay ÷ 12: the hourly rate
  day-weighted across the calendar year from `federal_min_jan1`,
  `federal_min_dec31` and `changed_on` (2007: $5.15 for 204 days, $5.85
  for 161 → $5.459), × 40 hours (the FLSA standard week) × 52 weeks ÷ 12;
  no statutory extra salaries (12 payments). Divided by the IMF PPPEX
  rate (1.0 for the US). 2006 $892.67, 2010-2025 $1,256.67 a month; 2026
  has no PPP rate yet and is not drawn. States' higher minimums are not
  the national statutory rate and are not drawn.
- **credit.npl**: IMF FSI non-performing loans, % of deposit takers'
  gross loans, via WDI (`common/wb_npl.csv`), 2009-2025, 0.96% in 2025.
  The FRBNY 90+-day household delinquency by type (`credit/delinquency.csv`)
  measures credit-report balances, not a bank NPL ratio, and is no longer
  drawn (nor its student-loan annotation).
- **security.suicide**: WHO GHO MH_12, age-standardised, both sexes
  (`common/who_gho.csv`), 2006-2023, 13.3 in 2023. The CDC crude rate
  (`social/death_rates.csv`, `suicide_rate`) is no longer drawn.
- **security.road_deaths**: WHO GHO RS_198 estimate (`common/who_gho.csv`),
  2006-2023, 18.4 in 2023. NHTSA FARS deaths within 30 days
  (`social/road_deaths.csv`) are no longer drawn. Note the WHO estimate
  rises from 11.9 (2019) to 18.4 (2023) per 100,000, a steeper climb than
  FARS shows (FARS 2023 is about 12.2 per 100,000 on the Census
  population); the two measure differently and are not compared on the
  plate.

No lens changed: the people lens stays the Census OPM/SPM, the credit
lens household debt by type, the security lens overdoses and firearms.
No slot is pending. The card stats for suicide and credit now read the
WHO and IMF FSI series the plates draw.
