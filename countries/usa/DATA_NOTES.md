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
