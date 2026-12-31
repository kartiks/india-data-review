# People data

The People area of [India Data Review](../README.md): how Indians spend their day, and how many they are by age and by
state. This folder holds the data pipeline (`pipeline/`), the datasets (`data/`) and the downloaded source files
(`sources/`). The website is in `../site/` (pages under `/people/`).

## What's covered

- **Time use**: minutes a day by activity, from MoSPI's Time Use Survey of 2019 and of 2024, through its official data
  service (api.mospi.gov.in). For men, women and all persons, in villages, towns and both, at three ages: 15 to 59, 60
  and over, 6 and over. The figures are averages over everyone in the group, whether or not they did the activity
  that day. The survey records the 24 hours from 4 AM on the day before the interview, in half-hours.
- **Population by age**: men and women by five-year age group on 1 March of 2011, 2016, 2021, 2026, 2031 and 2036.
- **Population by state**: on 1 October of each year from 2011 to 2036.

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
- **The next census, or new projections**: replace the projections with it. The site's pages say "projected" and "based on
  the 2011 Census" in several places (`site/src/pages/people/ages/`, `site/src/components/explain/AgeFinder.astro`).

The projections' PDF is the same file as the GDP area's (`gdp/sources/`), kept here too so that each area stands alone.

## What's in `data/`

| File | What it is |
|---|---|
| `people.json` | What the site reads: the time use of each group by activity, and the population by age and by state |
| `time_use.csv` | Every time use figure, at the survey's three levels of detail |
| `population_ages.csv`, `population_states.csv` | The population tables, in thousands |
| `sources.csv` | Every source file with its address, date and hash |
| `validation_report.md`, `validation_summary.json` | The checks and their results, for people and for the site |

## How it's checked

What each check does is at the top of [`checks.py`](pipeline/people_pipeline/checks.py). In short: every day adds up to
24 hours and every activity to its parts; totals lie between their parts; the 2024 survey agrees with the table in
MoSPI's press release; men's and women's figures are not swapped (the data service has done that to another survey);
ages add up to totals, and states to India; and the report's tables agree with each other.
