"""Where every figure comes from.

1. National accounts: MoSPI's official API (api.mospi.gov.in, the service behind
   esankhyiki.mospi.gov.in). Free, no key. Three series:
   - base 2011-12, "Current": 2011-12 onward, annual figures at every official
     estimate stage (First/Second Advance, Provisional, First/Second/Third
     Revised), plus quarterly figures (latest estimate only).
   - base 2011-12, "Back": 1950-51 to 2011-12 recomputed on the 2011-12 base
     (one estimate per year), so long-run growth is on one consistent basis.
   - base 2022-23, "Current": the new series released 27 Feb 2026, 2022-23
     onward (latest estimate per year only, plus quarters).
   Indicator codes 1-22 are national; 23-34 are the state accounts (annual
   only, latest estimate only, published on the 2011-12 base; no All-India row).

2. Union Budget GDP assumption: "GDP for BE ... has been projected at ...",
   printed under the Budget at a Glance headline table (indiabudget.gov.in).

3. Forecasts: the Economic Survey's and the RBI's growth projections, listed
   by hand in forecast_sources/*.json (each with the exact sentence and the
   official document it is quoted from; see forecasts.py).

4. Energy: MoSPI's energy balance (Energy Statistics India), from the same service: what India produces, imports and
   exports of each fuel, and who uses it, 2012-13 onward. Published once a year, with the latest year provisional.

5. Other countries: GDP per person and population of every country from the World Bank's World Development Indicators,
   1990 onward (free to reuse with credit, CC BY 4.0). Revised in place a few times a year.

6. Population, for figures per person: the 2019 population projections,
   MoSPI's press notes and National Accounts Statistics, and the RBI's
   handbook (see population_read.py).
"""

from pipeline_common import budget_glance

NAS_API = "https://api.mospi.gov.in/api/nas/getNASData"
NAS_PAGE_LIMIT = 200  # the API refuses larger pages

# (base year, series, frequency) combinations to download.
NAS_SERIES = [
    ("2011-12", "Current", "Annually"),
    ("2011-12", "Current", "Quarterly"),
    ("2011-12", "Back", "Annually"),
    ("2022-23", "Current", "Annually"),
    ("2022-23", "Current", "Quarterly"),
]
NAS_INDICATORS = range(1, 23)
# frequency -> (the code the API is asked with, how its rows name it). MoSPI documents the words as the codes, but since
# 29 December 2026 its server refuses anything but numbers in a code (HTTP 400).
FREQUENCIES = {"Annually": (1, "Annual"), "Quarterly": (2, "Quarterly")}

# State accounts (indicator codes 23-34): GSDP, NSDP, per-capita income, growth, value added by industry, taxes and
# subsidies on products, by state. MoSPI publishes them on the 2011-12 base only. The 2022-23 base is queried too, so
# that a state series on the new base arrives with the weekly refresh (the validation report then says so).
STATE_SERIES = [
    ("2011-12", "Current", "Annually"),
    ("2022-23", "Current", "Annually"),
]
STATE_INDICATORS = range(23, 35)

ENERGY_API = "https://api.mospi.gov.in/api/energy/getEnergyRecords"
# our key -> (types_of_flow_of_energy_code, how its rows name it). The service gives every year, whatever year is asked for.
ENERGY_FLOWS = {"supply": (2, "Energy Supply"), "consumption": (3, "Energy Consumption")}

# World Bank, World Development Indicators: our key -> its indicator code. The years asked for run past the present, so new ones come by themselves.
WORLD_BANK_API = "https://api.worldbank.org/v2/country"
WORLD_YEARS = "1990:2040"  # 1990 is the first year with incomes at comparable prices
WORLD_INDICATORS = {"gdp_per_person": "NY.GDP.PCAP.PP.KD", "people": "SP.POP.TOTL"}

FIRST_BUDGET = 2011  # 2011-12: first budget whose GDP assumption is on the 2011-12 base's era
LATEST_BUDGET = budget_glance.LATEST_BUDGET  # set in pipeline_common/budget_glance.py, which the budget area reads too


def budget_glance_urls(start: int) -> list[str]:
    """Budget at a Glance headline table (the page that states the GDP assumption)."""
    return [budget_glance.url(start, LATEST_BUDGET)]


BUDGETS = list(range(FIRST_BUDGET, LATEST_BUDGET + 1))
