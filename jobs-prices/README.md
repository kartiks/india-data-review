# Jobs, prices and household spending

The jobs and prices area of [India Data Review](../README.md): India's rural and urban indicators from MoSPI's
surveys and price releases, the Labour Bureau's prices for farm and rural labourers and the RBI's Handbook of
Statistics on Indian States, checked automatically. This folder holds the data pipeline (`pipeline/`), the datasets (`data/`) and the
downloaded source files (`sources/`). The website pages are under `/jobs-prices/` in `../site/`.

## What's covered

Mostly from MoSPI's official data service (api.mospi.gov.in, behind esankhyiki.mospi.gov.in; no key), which also
serves the Labour Bureau's CPI-AL/RL; the base-2024 CPI from MoSPI's press releases on PIB; HCES Table A2 from
mospi.gov.in; and state comparisons from the RBI's handbook:

- **Jobs: Periodic Labour Force Survey (PLFS)**, `/api/plfs/getData`
  - participation, worker ratio and unemployment by state, sex, age, area, education, religion and social group:
    annual (calendar years 2022 onward), quarterly (urban from April–June 2018, rural too from 2025), monthly (from 2025);
  - workers by type of work, industry, employer and occupation; job conditions of regular employees (July–June
    years from 2017-18); average earnings (regular, casual, self-employed).
- **Consumer Price Index**, base 2012, `/api/cpi/getCPIIndex`: January 2013 to December 2025. Every group and item
  group for All India; the general index for every state. Asked for a month or two at a time (`sources.CPI_MONTHS`):
  over several pages the service repeats some rows and leaves out as many. Any other table with repeated rows is asked for
  again in pages of another size: the same rows again are MoSPI's own repetition, other ones mean that some are missing,
  and the download is refused.
- **Consumer Price Index, base 2024** (from January 2026), from MoSPI's monthly press releases on PIB, listed by hand
  in `sources.CPI2024_RELEASES` (add each new month's page). The API lists base-2024 filters but returns no figures
  yet. The pipeline keeps each release's content (title to end, without the page's visitor counter) and its PDF where
  one is attached, and reads the HTML tables (`cpi2024.py`): 12 divisions and their All-India row (code 00), 43
  groups, 36 states, and the All-India series from January 2025. The first release also gives the linking factors
  and old vs new weights.
- **CPI for agricultural and rural labourers** (Labour Bureau), `/api/cpialrl/getCpialrlRecords`: base 1986-87 and,
  from June 2025, base 2019.
- **Household Consumption Expenditure Survey** (HCES) 2022-23 and 2023-24, `/api/hces/getHcesRecords`. MoSPI publishes
  rural and urban figures only; for an overall (rural + urban) average the pipeline also downloads Table A2 of MoSPI's
  full 2023-24 report (`sources.HCES_REPORT_TABLES`), the survey's estimated number of persons in each state's rural and
  urban areas, and weights the two averages by it (`hces.overall`). The 2022-23 report's tables are not online
  as files, so overall figures are for 2023-24.
- Since 29 December 2026 MoSPI's server refuses anything but numbers in a parameter ending `_code` (HTTP 400), although
  its documentation gives names. The farm labourers' index and the HCES are therefore asked by their place in MoSPI's list
  (`sources.INDICATOR_NUMBERS`), and the download stops if another indicator comes back.

- **RBI Handbook of Statistics on Indian States** (latest edition, `rbi.py`): tables 8–9 (unemployment by state, rural and
  urban, 1993-94 to 2023-24 and calendar year 2025, compiled from MoSPI's NSS and PLFS surveys), 19–20 (income per person), 21–22 (state
  GDP), 108 (average CPI inflation by state) and 112–115 (rural daily wages of men, from the Labour Bureau). The
  pipeline finds each table's file on the handbook page by its number and checks its title: the Excel file where there
  is one, otherwise the PDF (RBI gives only PDFs for the 2025-26 edition).

## Run it

In `pipeline/`:

```bash
uv run python -m jobs_prices_pipeline    # build data/ and run every check; options below
uv run pytest
```

The options are the same in every area ([Run it](../README.md#run-it)). Here `--refresh-api` re-downloads MoSPI's API
and the RBI handbook tables, and `--refresh` also the press releases and report tables.

The code, in `pipeline/jobs_prices_pipeline/`: `sources.py` (what is downloaded) and `fetch.py`; one reader per
source (`plfs.py`, `prices.py`, `hces.py`, `cpi2024.py`, `rbi.py`, sharing `common.py`); `build.py`, which writes
`data/`; and `checks/`, one module per topic, which writes the validation report.

A full download is about 1,600 API pages (30 to 60 minutes). The API keeps only the latest figures, so when a
re-download differs, the old file is kept in `sources/snapshots/`.

## Keeping it up to date

Most of this area refreshes itself every week. One source still needs a person each month: the base-2024 consumer
price index. The full list for the site is in [Keeping the data up to date](../README.md#keeping-the-data-up-to-date).

### Every week, automatically

[The weekly refresh](../README.md#the-weekly-refresh) runs `--refresh-api`: everything from MoSPI's data service
(PLFS, CPI base 2012, CPI for farm and rural labourers, HCES) and the RBI handbook tables. Nothing needs doing unless
a run fails.

It does **not** download the base-2024 CPI press releases or the HCES report tables again: those are fixed
documents. A release listed in `CPI2024_RELEASES` but not yet downloaded is downloaded by the next run, but add new
releases by hand as below, so that you see the checks.

It does notice when they are out of date: if the latest base-2024 month's release (about the 12th of the next month)
is more than 45 days old, so the following month's release has been out for about two weeks, the refresh exits with
code 10 after building and checking (`sources.cpi2024_overdue`). The weekly refresh still commits the data, then
fails the run (so GitHub emails) until the new month is added.
Only `--refresh-api` and `--refresh` do this: the plain build, and `scripts/ci.sh`, keep passing on committed data
however much time has passed.

### Each month

**Consumer prices, base 2024 (12th of the month), by hand.** MoSPI's data service does not yet return the base-2024
index, so:

1. Find the release on PIB: search pib.gov.in for "Press Release of Consumer Price Index on Base 2024=100 for
   <Month>, <year>", and copy the address of the English page
   (`https://www.pib.gov.in/PressReleasePage.aspx?PRID=…&reg=3&lang=1`).
2. Add it to `CPI2024_RELEASES` in `pipeline/jobs_prices_pipeline/sources.py`, keyed by the index month
   (`"2026-10": "…"`).
3. Run `uv run python -m jobs_prices_pipeline --fetch`. It downloads only the new release (page content and PDF),
   reads it, and checks it against its PDF and the earlier releases. The previous month's figures move from
   provisional to final.
4. Commit `sources/` and `data/` on a branch, and open a pull request ([Local CI](../README.md#local-ci)).

Jobs (PLFS monthly bulletin mid-month, quarterly bulletin each quarter) and farm and rural labourers' prices (end of
the month) need nothing: the weekly refresh brings them in.

### Each December: a new RBI handbook edition

RBI publishes the Handbook of Statistics on Indian States each year, usually in December. The weekly refresh picks
it up: it reads the handbook page, finds the same table numbers in the new edition and checks their titles; the old
edition's files are kept in `sources/snapshots/`. It reads the table's Excel file, or its PDF where RBI gives no Excel
file (2025-26): each page has one ruled table, read cell by cell (`rbi.pdf_sheets`). If RBI drops a table number or retitles it, that run fails with the
table number. The title check looks for words a pair of tables share (both unemployment tables, both state GDP
tables), so if RBI swaps the members of a pair the fetch still passes; the checks then catch it (rural and urban
unemployment by each sheet's sub-title, current and constant prices by the state GDP and income checks). Still,
when a new edition arrives, look over the `Data refresh` commit and the States page. To fix a numbering
change, update `RBI_STATE_TABLES` in `rbi.py` and run `--refresh-api`. Read the notes under the tables too: when the
handbook averages a year over some of its months, list them in `PART_YEARS` in `checks/states.py` (2025-26 state
inflation covers April to December 2025). An edition gives the last ten years or so of some tables, so the oldest year
leaves `rbi_states.csv` with each new one (2014-15 of tables 108 and 112–115 in 2025-26).

### When MoSPI's data service carries the base-2024 index

Check now and then with `https://api.mospi.gov.in/api/cpi/getCPIIndex?base_year=2024&series=Current&year=2026&Format=JSON&limit=5`
(the base-2024 series numbers states differently: All India is `state_code=1`). When it returns rows, add base-2024
queries to `queries()` in `sources.py`, read them in `prices.py` beside the base-2012 ones, and compare them with
the press-release figures before switching the site over; the release reader can then be retired.

### New survey rounds

New PLFS releases, CPI-AL/RL months and HCES rounds arrive through the weekly refresh with no code change
(the base-2012 CPI ended with 2025, and base-2024 months are added by hand, above). A new indicator, a new
breakdown or a renamed field needs code: the field names are listed in `plfs.py` (`PLFS_FIELDS`) and `build.py` (`HCES_SITE`) and the
checks will fail on anything they cannot read.

### When MoSPI takes rows out

The fetch refuses a re-download with more than 5% fewer rows than the saved file, and the weekly refresh then holds
back the whole area. If MoSPI really has taken rows out (compare with its own bulletin), choose one:

- **Keep them:** list the file and the fields that pick out the rows in `WITHDRAWN` in `sources.py`. The fetch stops
  counting them as missing, the build reads them from the newest earlier download that has them (kept in
  `sources/snapshots/`), and the validation report lists them. Remove the entry once MoSPI serves them again.
- **Drop them:** remove `"records"` from the file's entry in `sources/manifest.json` and download again. For All India's
  rates of a whole quarter or month, also add it to `NOT_PUBLISHED` in `checks/jobs.py`.

### A new survey year

MoSPI may publish a new year of the annual jobs figures in stages. The pages are about the newest year, so it goes on the
site only once it has what the pages show and the year before has (`years.py`): the rates for the Jobs page, workers and
earnings together for the Work page, job conditions by themselves. Until then the pages keep the year before, the CSV
files have what there is, and the validation report says what is missing ("Not on the site yet"). A few states missing
don't hold a year back; the report names a state that has gone.

If a year is still held back after 8 weeks, the weekly refresh commits the data and then fails the run (exit code 10, as
for the base-2024 CPI). Compare with MoSPI's annual report. If MoSPI has dropped something for good, or given it a new
name, add it to `PLFS_DROPPED` in `sources.py` as the report names it, with the first year without it, and see that the
page that shows it still reads well.

### When MoSPI puts figures under the wrong labels

A quarter whose sexes, sectors or states are mixed up can pass every other check, since its three rates still agree with
each other. From 2025 each quarter's All-India rates are compared with the average of its months (`check_quarters`). If
MoSPI's bulletin contradicts the data service, add the quarter and a few of the bulletin's figures to `PLFS_BULLETIN`
in `sources.py` (for the distribution of workers, `plfs/quarterly/ind04`, by sector, sex and industry, such as
`("urban", "male", "05-43 (secondary)")`): the build then reads that quarter from the newest download that agrees with
the bulletin, and goes back to the current one by itself once MoSPI has corrected it. The build's output then says that
the entry can go. A quarter that was wrong from its first download has no right one to go back to: the area's data then
stays as it was until MoSPI corrects it.

### When a check fails

Every allowed exception is in `pipeline/jobs_prices_pipeline/checks/` (one module per topic), as a reason
(`LEFT_OUT`, `ALL_INDIA_STATUS`, `HCES_MISMATCH`, `BACKTICK` …) and the rule that applies it. Figures the site must
not show are flagged by the readers (`plfs.flag_rates` for jobs, `hces.read` for spending), with the reason kept in
the CSV's `left_out` column. Read the failure
in `data/validation_report.md`, compare the figure with MoSPI's own publication, and only then add a rule.

## What's in `data/`

| File | What it is |
|---|---|
| `jobs_prices.json` | What the site shows, in compact form (text columns stored once in `labels`) |
| `plfs_rates.csv` | Participation, worker ratio and unemployment; `left_out` gives the reason where a combination is not shown |
| `plfs_workers.csv`, `plfs_conditions.csv`, `plfs_earnings.csv` | Workers by breakdown (industry and occupation at every level MoSPI publishes), job conditions (by July–June year, and by calendar year from 2022), earnings |
| `cpi.csv`, `cpialrl.csv` | Price indices and inflation |
| `cpi2024.csv` | Every figure read from the base-2024 releases, with the release it came from |
| `hces.csv` | Household spending; `left_out` as above |
| `rbi_states.csv` | Every value read from the RBI handbook tables, with the table, unit and any footnote flag |
| `hces_overall.csv` | Rural + urban spending per person and food share, with the persons used as weights |
| `sources.csv` | Every downloaded file: key, URL, SHA-256, date. Each CSV row names its source key |
| `validation_report.md` | Every check and the reason for every allowed exception |
| `validation_summary.json` | The same results for programs (the site reads it): PASSED or FAILED, and checks, failures and allowed exceptions per group of checks |

Columns ending `_as_printed` are filled only where MoSPI's text is not simply the number (`NaN`, `l0.8` …).

## Checks

- **Jobs**: All India has every quarter and month; men's All-India participation and worker ratio are well above women's,
  and no quarter before 2025 is newly left out (MoSPI has served quarters with the sexes swapped); men's shares in
  industry are above women's and rural shares in farming above urban ones; every year on the site has what the year
  before has; worker ratio = participation × (1 − unemployment rate) within rounding; persons between men and women,
  rural + urban between rural and urban; each quarter's All-India rates within 1 point of the average of its
  three months (from 2025, when the monthly figures start); shares of workers add up to 100%.
- **Prices**: every inflation rate reproduced from the index a year earlier; combined between rural and urban;
  no missing months, nor a missing item group of All India in any month.
- **RBI handbook**: every table read with at least 30 states (18 for wage tables), each sheet in the table's unit and
  with one of its expected sub-titles (`RBI_STATE_TABLES` in `rbi.py`; the site looks figures up by sub-title); the
  handbook's state inflation for every year equals the average inflation worked out from MoSPI's own monthly indices
  (within 0.15 points; from January 2026 the base-2024 releases chained on with their year-on-year inflation, so
  2026-27 onward can be compared too; 2025-26 over April to December, the months the handbook averages). Each pair not compared is counted under its reason: the April-May 2020 lockdown
  months (2020-21 and 2021-22, allowed), a state with no MoSPI index under the handbook's name (or in no base-2024
  release at all), or a year not published yet; any other missing month fails, including one missing from a single
  release for a state the releases carry. Overall unemployment lies between
  men's and women's; the All-India rural wage lies within the states' range. State GDP and income per person:
  current and constant prices are equal in the base year (2011-12) and current ≥ constant after it, and GSDP ÷ per
  capita NSDP is the same at current and constant prices within 25% (it is population × GSDP/NSDP).
- **New price series**: headline sentence, summary table and annexures agree; page tables match the PDF; later
  releases revise only the previous month's provisional figures; linking factor = 2025 average new ÷ old.
- **Spending**: the 12 spending classes reproduce the average; item categories add up to the food and non-food
  totals, and those to the average. Table A2's averages match the data service's; its states' persons add up to All
  India; every overall average lies between the rural and urban averages.

### Problems found in MoSPI's data (each left out and listed in the report)

- PLFS figures with transcription errors, mostly quarterly: letters for digits (`l0.8`, `IN.4`, `20J`) and
  combinations that break the identities above (April–June 2019 urban unemployment shows 21.6%; the bulletin says 8.9%).
  The build leaves such combinations out whole (`plfs.flag_rates`).
- All-India shares of workers by type of work do not add up to 100%; states' do.
- Thousands of "distribution of workers" rows with two breakdowns at once (type of work within an industry), not read. The
  quarterly rows that name the broad industry twice, in two fields, are read (`BROAD_INDUSTRY` in `plfs.py`).
- 2025 current-weekly-status self-employment shares whose parts do not add up.
- HCES 2022-23 rural spending by item category for six states (Goa, Gujarat, Haryana, Himachal Pradesh,
  Jharkhand, Karnataka) that adds up to other states' averages.
- Delhi's farm labourers' index (base 2019) published as 0.00.
- The July 2026 CPI release page prints one food index as `109.\`39`; the next release's final figure is used.
- Since November 2026 the annual PLFS files have a new layout, read so that the data keeps its earlier labels
  (`plfs.py`): years as `PLFS 2025` (read as `2025`); each rate row names only its own breakdown, with the others
  blank where they said `all`; occupation (NCO) and industry (NIC) at every level in one field (each level becomes a
  breakdown of its own: `nco_division`, `nco_subdivision`, `nco_group`, `nic_section` … `nic_class`, in the CSV
  only); and job conditions by calendar year inside the distribution of workers (in `plfs_conditions.csv`; the site
  keeps the July–June years). Rows with two breakdowns at once (type of work within an industry) are not read.
- Education rates are for ages 15 and over: MoSPI's own `all` row for that breakdown is the 15-and-over figure. Until
  November 2026 they were labelled "All ages", and in 67 cells the "All ages" total was the 15-and-over figure; the
  new layout corrects both.
- One annual figure with no value for one category (Andhra Pradesh 2025, secondary sector): its shares add up to
  less than 100%, and the report names the missing category.
- Quarterly PLFS figures of 14 states (Jammu & Kashmir to West Bengal, in alphabetical order) were each other's, one
  place along the list, from October–December 2020 to April–June 2025, and their participation in July–September 2025
  too: the service had Jharkhand's figures under Jammu & Kashmir, and so on. (Unemployment at ages 15 and over in
  April–June 2019 fits the same pattern; almost all of it breaks the identity above, so it is left out.) MoSPI corrected this in December 2026 in what it now serves. Those states' rows from the
  earlier download are not used, nor if MoSPI serves them again (`PLFS_STATES_MIXED_UP` in `sources.py`). The site shows no quarterly figures by state.
- In the course of that correction, the worker ratio, unemployment and distribution of workers for the quarters to 2024
  dropped out of the service (by 19 December 2026). They are kept from the earlier download for All India and the other
  states (`WITHDRAWN` above), not left out. Each quarter is looked at by itself, as MoSPI may bring them back a few at a
  time, and the checks fail if All India lacks a quarter or a month in towns, villages or both together. What the newest
  quarter or month lacks is only a note in the report if no earlier download had it, as MoSPI may publish participation
  before unemployment. (For a new survey year, see "A new survey year" above.) A download that lacks a year, quarter or month the saved file has is refused, unless `WITHDRAWN`
  lists it.
- Since December 2026, participation, worker ratio and unemployment for April–June and July–September 2025 have the
  sexes and the sectors swapped with each other ("rural + urban, female" is the figure for all persons in towns). They
  are kept from the earlier download, which agrees with MoSPI's bulletin (`PLFS_BULLETIN` above).
- Since December 2026 the yearly shares of workers by industry and occupation, and the yearly earnings, are cut off to one
  decimal instead of being given to two (12.38% is now 12.3%). Where a figure is the one saved before, cut off, the full
  figure from the earlier download is used (`CUT_OFF` in `sources.py`). A year MoSPI adds from now on will have only cut
  figures, whose sum falls short of 100% by 0.05 a category on average; the check allows 0.08 there (`SHARE_CUT` in
  `checks/jobs.py`). The build stops if a state, industry or occupation gets a new name there, as its full figures would
  otherwise be lost without a word; read both names as one in `common.uncut` then.
