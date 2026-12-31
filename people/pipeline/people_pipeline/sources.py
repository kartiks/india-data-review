"""Where every figure comes from.

1. Time use: MoSPI's Time Use Survey, 2019 and 2024 (January to December), from its data service
   (api.mospi.gov.in/api/tus/getTusRecords, free, no key). Indicator 8: the minutes a day an average person spends on
   each activity, counting people who did none of it, so that a day adds up to 1,440 minutes. All India only.
2. MoSPI's press release on the 2024 survey (PIB), whose Table 3 gives each activity's share of the day: used to check 1.
3. Population: the official projections for 2011 to 2036 made from the 2011 Census (National Commission on Population,
   November 2019). Table 14: states on 1 October of each year; Table 18: India by age and sex on 1 March of every fifth
   year; Table 19: the same as shares, used to check Table 18.
"""

API = "https://api.mospi.gov.in/api/tus/getTusRecords"
PAGE_LIMIT = 200  # the API refuses larger pages
TIME_INDICATOR = 8
TIME_INDICATOR_NAME = "Minutes spent on an average per person in different activity in a day irrespective of major activity"
SURVEYS = ("2019", "2024")
# Our id -> MoSPI's age_group_code and the name its rows carry. It has 6-14 and 15-29 too, which the site does not show.
AGES = {"15-59": (3, "15-59 Years"), "60+": (4, "60 Years and Above"), "6+": (5, "All (6 Years and Above)")}

PRESS_RELEASE = {
    "key": "tus/press-release-2024",
    "url": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2106113&reg=3&lang=1",
    "title": "MoSPI, press release on the Time Use Survey 2024, 25 February 2025",
    "year": "2024",
}

PROJECTIONS = {
    "key": "population/projections-2019",
    "url": "https://nhm.gov.in/New_Updates_2018/Report_Population_Projection_2019.pdf",
    "title": "Census of India 2011: Population Projections for India and States 2011-2036, Report of the Technical "
             "Group on Population Projections (National Commission on Population, November 2019)",
}
PROJECTION_YEARS = range(2011, 2037)
AGE_YEARS = ("2011", "2016", "2021", "2026", "2031", "2036")
TABLE_18_PAGES = (165, 166)  # of the PDF, from 1
TABLE_19_PAGE = 167
# Table 14, PDF page -> the states across it, as printed. Their columns are numbered through the table, three each.
TABLE_14_PAGES = {
    125: ("INDIA", "JAMMU & KASHMIR (UT)", "HIMACHAL PRADESH"),
    126: ("PUNJAB", "HARYANA", "NCT OF DELHI"),
    127: ("RAJASTHAN", "UTTAR PRADESH", "BIHAR"),
    128: ("ASSAM", "WEST BENGAL", "JHARKHAND"),
    129: ("ODISHA", "CHHATTISGARH", "MADHYA PRADESH"),
    130: ("GUJARAT", "MAHARASHTRA", "ANDHRA PRADESH"),
    131: ("KARNATAKA", "KERALA", "TAMIL NADU"),
    132: ("CHANDIGARH", "UTTARAKHAND", "SIKKIM"),
    133: ("ARUNACHAL PRADESH", "NAGALAND", "MANIPUR"),
    134: ("MIZORAM", "TRIPURA", "MEGHALAYA"),
    135: ("DAMAN & DIU", "DADRA & NAGAR HAVELI", "GOA"),
    136: ("LAKSHADWEEP", "PUDUCHERRY", "ANDAMAN & NICOBAR ISLANDS"),
    137: ("TELANGANA", "LADAKH"),
}
# States as the site names them, where that is not the printed name in title case. Dadra & Nagar Haveli and Daman & Diu
# became one territory in 2020 and are added up here.
MERGED = "Dadra & Nagar Haveli & Daman & Diu"
STATE_NAMES = {
    "INDIA": "All India", "JAMMU & KASHMIR (UT)": "Jammu & Kashmir", "NCT OF DELHI": "Delhi",
    "DAMAN & DIU": MERGED, "DADRA & NAGAR HAVELI": MERGED,
}


def queries() -> list[tuple[str, dict, dict]]:
    """(manifest key, parameters, what every row must say it is) for each file asked from MoSPI's data service."""
    return [(f"tus/{year}/{age.replace('+', '-and-over')}", {"indicator_code": TIME_INDICATOR, "year": year, "age_group_code": code},
             {"indicator": TIME_INDICATOR_NAME, "year": year, "age_group": name, "state": "All India", "unit": "mins"})
            for year in SURVEYS for age, (code, name) in AGES.items()]
