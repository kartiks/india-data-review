# People data

The People area of [India Data Review](../README.md): how Indians spend their day, how many they are by age and by
state, and how their young children grow. This folder holds the data pipeline (`pipeline/`), the datasets (`data/`) and the downloaded source files
(`sources/`). The website is in `../site/` (pages under `/people/`).

## What's covered

- **Time use**: minutes a day by activity, from MoSPI's Time Use Survey of 2019 and of 2024, through its official data
  service (api.mospi.gov.in). For men, women and all persons, in villages, towns and both, at three ages: 15 to 59, 60
  and over, 6 and over. The figures are averages over everyone in the group, whether or not they did the activity
  that day. The survey records the 24 hours from 4 AM on the day before the interview, in half-hours.
- **Population by age**: men and women by five-year age group on 1 March of 2011, 2016, 2021, 2026, 2031 and 2036.
- **Population by state**: on 1 October of each year from 2011 to 2036.
- **Children under five**: the share too short for their age (stunted), too thin for their height (wasted), too light for
  their age (underweight) and, from six months, anaemic, by state and in villages and towns, in the National Family Health
  Surveys of 2015-16 and 2019-21, through MoSPI's data service. For 2023-24, only the two figures for all India in the Health
  Ministry's press release: that survey is not in the data service yet, and its factsheets are on the site of the institute
  that made it, whose terms are to be cleared first (issue #5).

Both population tables are the official **projections** (National Commission on Population, November 2019), based on
the 2011 Census (the 2011 figures by age are the census's, smoothed). They are not counts, and the site says so.

The site uses the state figures for the Budget per person and for GDP › States; the national accounts' own population is in
the [GDP area](../gdp/README.md#population).

## Run it

In `pipeline/`:

```bash
uv run python -m people_pipeline   # build data/ and run every check; options below
uv run pytest
```

The options are the same in every area ([Run it](../README.md#run-it)), without `--refresh-api`: nothing here is
refreshed weekly.

## Keeping it up to date

Everything here is **updated by hand**, because nothing is revised in place: each survey is published once, years after
the last (2019, then 2024), and the projections are one report.

- **A new Time Use Survey**: add its year to `SURVEYS` in `pipeline/people_pipeline/sources.py`, and MoSPI's press release
  about it (`PRESS_RELEASE`), whose table the checks compare with; then run with `--fetch`. The site shows the newest
  survey first and offers the others.
- **The 2023-24 family health survey by state**, once it is in MoSPI's data service: add its name there to `NFHS_ROUNDS`,
  run with `--fetch`, and take out `NFHS_NEW_ROUND` and what reads it. The site then shows its states by itself, but its notes say that they are
  missing: change them in `site/src/components/explain/Children.astro`, `site/src/pages/people/children/index.astro` (`SRC`) and
  `site/src/pages/people/sources/index.astro`.
- **The next census, or new projections**: replace the projections with it. The site's pages say "projected" and "based on
  the 2011 Census" in several places (`site/src/pages/people/ages/`, `site/src/components/explain/AgeFinder.astro`).

The projections' PDF is the same file as the GDP area's (`gdp/sources/`), kept here too so that each area stands alone.

## What's in `data/`

| File | What it is |
|---|---|
| `people.json` | What the site reads: the time use of each group by activity, the population by age and by state, and children's growth and anaemia |
| `time_use.csv` | Every time use figure, at the survey's three levels of detail |
| `population_ages.csv`, `population_states.csv` | The population tables, in thousands |
| `child_health.csv` | Every figure on children, in % |
| `sources.csv` | Every source file with its address, date and hash |
| `validation_report.md`, `validation_summary.json` | The checks and their results, for people and for the site |

## How it's checked

What each check does is at the top of [`checks.py`](pipeline/people_pipeline/checks.py). In short: every day adds up to
24 hours and every activity to its parts; totals lie between their parts; the 2024 survey agrees with the table in
MoSPI's press release; men's and women's figures are not swapped (the data service has done that to another survey);
ages add up to totals, and states to India; the report's tables agree with each other; and the figures on children lie between villages' and towns' and agree with the
Health Ministry's press releases.

One group is left out: villages of Delhi in 2015-16, printed as 0.6% of children wasted and 1.3% underweight, against 16% and
27% in all Delhi, because too few children were surveyed there. Ladakh, and Dadra & Nagar Haveli and Daman & Diu, have no
2015-16 figure as they now stand, since rates cannot be added up or split.
