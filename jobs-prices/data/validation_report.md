# Data validation report

Jobs (PLFS), consumer prices (CPI, CPI-AL/RL) and household spending (HCES) from MoSPI's official data service (CPI-AL/RL is the Labour Bureau's), the base-2024 CPI from MoSPI's press releases on PIB, and state comparisons from the RBI's Handbook of Statistics on Indian States. Every allowed exception lists its reason.

**Result: PASSED** (635922 checks, 0 failures)

## ✅ Every published value is understood
486545 checks, 0 failures.

- Allowed (19): MoSPI's data service returns characters instead of a number for this figure. It is left out. Cases:
  - quarterly, 2019, Q3, Kerala, urban, male, 15 years and above ur printed as 'l0.8'
  - quarterly, 2019, Q3, Madhya Pradesh, urban, person, All ages ur printed as '12. I'
  - quarterly, 2019, Q4, Assam, urban, female, All ages ur printed as '20. I'
  - quarterly, 2020, Q1, Telangana, urban, female, 15-29 years ur printed as '31.S'
  - quarterly, 2020, Q2, Gujarat, urban, person, All ages ur printed as '10.S'
  - quarterly, 2020, Q3, Madhya Pradesh, urban, male, All ages ur printed as 'IN.4'
  - quarterly, 2021, Q1, All India, urban, female, All ages ur printed as '11&'
  - quarterly, 2021, Q1, Telangana, urban, female, All ages ur printed as 'II.8'
  - quarterly, 2021, Q2, Uttarakhand, urban, person, All ages ur printed as 't2.3'
  - quarterly, 2021, Q3, Jharkhand, urban, person, 15 years and above ur printed as 'S.5'
  - quarterly, 2021, Q4, Gujarat, urban, female, 15 years and above wpr printed as '16?'
  - quarterly, 2021, Q4, Jharkhand, urban, male, 15 years and above ur printed as 'S.6'
  - quarterly, 2021, Q4, Jharkhand, urban, person, 15 years and above ur printed as 'S.S'
  - quarterly, 2021, Q4, Karnataka, urban, person, All ages ur printed as 'IS.2'
  - quarterly, 2022, Q2, Bihar, urban, person, 15 years and above ur printed as 'I 1.3'
  - quarterly, 2022, Q2, Bihar, urban, person, All ages ur printed as 'I 1.3'
  - quarterly, 2022, Q2, Chhattisgarh, urban, person, 15 years and above ur printed as 'I 1.3'
  - quarterly, 2022, Q2, Chhattisgarh, urban, person, All ages ur printed as 'II.3'
  - quarterly, 2022, Q3, Jharkhand, urban, female, 15 years and above ur printed as '6. I'
- Allowed (2592): MoSPI's data service returns some 'percentage distribution of workers' rows with two breakdowns at once (type of work within an industry, All India, since November 2026). The site does not use them; they are not read. Cases:
  - plfs/annual/ind04: 2022, All India, rural + urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2023, All India, rural + urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2024, All India, rural + urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2025, All India, rural + urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2022, All India, rural, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2023, All India, rural, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2024, All India, rural, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2025, All India, rural, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2022, All India, urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2023, All India, urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2025, All India, urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2024, All India, urban, female, PS+SS 01-03 (agriculture) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2023, All India, rural + urban, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2024, All India, rural + urban, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2022, All India, rural + urban, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2025, All India, rural + urban, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2023, All India, rural, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2024, All India, rural, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2025, All India, rural, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - plfs/annual/ind04: 2022, All India, rural, female, PS+SS 05-09 (mining & quarrying) × 1.self-employed: own account worker, employer
  - and 2572 more (see the CSV)
- Allowed (3): MoSPI's data service no longer returns these rows. They are kept from the last download that had them (listed in sources.WITHDRAWN). Cases:
  - plfs/quarterly/ind02: 5589 rows from sources/snapshots/2026-11-15T010903Z/plfs/quarterly/ind02.json
  - plfs/quarterly/ind03: 5589 rows from sources/snapshots/2026-11-15T011046Z/plfs/quarterly/ind03.json
  - plfs/quarterly/ind04: 7452 rows from sources/snapshots/2026-11-15T011318Z/plfs/quarterly/ind04.json
- Allowed (6): MoSPI's data service returns these quarters under the wrong labels (since December 2026, two quarters of 2025 with the sexes and the sectors swapped with each other), which its own bulletin contradicts. They are read from the last download that agrees with the bulletin (sources.PLFS_BULLETIN). Cases:
  - plfs/quarterly/ind01: Apr-Jun 2025, 621 rows from sources/snapshots/2026-11-15T010711Z/plfs/quarterly/ind01.json
  - plfs/quarterly/ind01: Jul-Sep 2025, 621 rows from sources/snapshots/2026-11-15T010711Z/plfs/quarterly/ind01.json
  - plfs/quarterly/ind02: Apr-Jun 2025, 621 rows from sources/snapshots/2026-11-15T010903Z/plfs/quarterly/ind02.json
  - plfs/quarterly/ind02: Jul-Sep 2025, 621 rows from sources/snapshots/2026-11-15T010903Z/plfs/quarterly/ind02.json
  - plfs/quarterly/ind03: Apr-Jun 2025, 621 rows from sources/snapshots/2026-11-15T011046Z/plfs/quarterly/ind03.json
  - plfs/quarterly/ind03: Jul-Sep 2025, 621 rows from sources/snapshots/2026-11-15T011046Z/plfs/quarterly/ind03.json
- Allowed (1): Rows kept from an earlier download of MoSPI's data service, for the 14 states and the quarters in which that download gives them each other's figures (sources.PLFS_STATES_MIXED_UP). They are not read. The site does not show quarterly figures by state. Cases:
  - plfs/quarterly/ind04: 2856 rows
- Allowed (4): Since December 2026, MoSPI's data service cuts yearly shares of workers by industry and occupation, and yearly earnings, off to one decimal (12.38% is now 12.3%). Where a figure is the one saved before, cut off, the full figure is used (sources.CUT_OFF). Cases:
  - plfs/annual/ind04: 47,651 figures
  - plfs/annual/ind06: 1,197 figures
  - plfs/annual/ind07: 1,141 figures
  - plfs/annual/ind08: 1,197 figures

## ✅ Jobs: no quarter or month missing
315 checks, 0 failures.


## ✅ Jobs: every year on the site is complete
15 checks, 0 failures.

- job conditions, 2020-21: Dadra & Nagar Haveli has no 1.with no written job contract, 2.not eligible for paid leave, 3.without any social security benefit, 4.not eligible for paid leave, w.o. written job contract and w.o. any SSB
- job conditions, 2020-21: Daman & Diu has no 1.with no written job contract, 2.not eligible for paid leave, 3.without any social security benefit, 4.not eligible for paid leave, w.o. written job contract and w.o. any SSB

## ✅ Jobs: worker ratio = participation × (1 − unemployment rate)
27337 checks, 0 failures.

- Allowed (139): MoSPI's PLFS figures in its data service carry transcription errors, mostly in the quarterly series: letters for digits ('l0.8', 'IN.4', '20J') and figures that cannot all be right (participation, worker ratio and unemployment must satisfy worker ratio = participation × (1 − unemployment rate); a total must lie between its two parts). Apr–Jun 2019, for example, shows urban unemployment of 21.6% where MoSPI's bulletin says 8.9%. Each combination below is left out of the site whole, since which of its figures is wrong cannot be told; plfs_rates.csv keeps it with the reason. Cases:
  - quarterly, 2019, Q2, All India, urban, female, 15 years and above: inconsistent: participation 19.0 and unemployment 27.4 give a worker ratio of 13.8, published 16.9
  - quarterly, 2019, Q2, All India, urban, female, All ages: inconsistent: participation 15.0 and unemployment 27.4 give a worker ratio of 10.9, published 13.3
  - quarterly, 2019, Q2, All India, urban, male, 15 years and above: inconsistent: participation 73.3 and unemployment 20.1 give a worker ratio of 58.6, published 67.3
  - quarterly, 2019, Q2, All India, urban, male, All ages: inconsistent: participation 56.3 and unemployment 20.1 give a worker ratio of 45.0, published 51.6
  - quarterly, 2019, Q2, All India, urban, person, 15 years and above: inconsistent: participation 46.5 and unemployment 21.6 give a worker ratio of 36.5, published 42.4
  - quarterly, 2019, Q2, Andhra Pradesh, urban, female, 15 years and above: inconsistent: participation 23.9 and unemployment 17.6 give a worker ratio of 19.7, published 20.8
  - quarterly, 2019, Q2, Andhra Pradesh, urban, female, All ages: inconsistent: participation 19.3 and unemployment 17.6 give a worker ratio of 15.9, published 16.8
  - quarterly, 2019, Q2, Andhra Pradesh, urban, male, 15 years and above: inconsistent: participation 72.2 and unemployment 9.3 give a worker ratio of 65.5, published 66.7
  - quarterly, 2019, Q2, Andhra Pradesh, urban, male, All ages: inconsistent: participation 56.2 and unemployment 9.3 give a worker ratio of 51.0, published 51.8
  - quarterly, 2019, Q2, Andhra Pradesh, urban, person, 15 years and above: inconsistent: participation 47.4 and unemployment 10.5 give a worker ratio of 42.4, published 43.1
  - quarterly, 2019, Q2, Assam, urban, female, 15 years and above: inconsistent: participation 13.8 and unemployment 8.1 give a worker ratio of 12.7, published 11.4
  - quarterly, 2019, Q2, Assam, urban, female, All ages: inconsistent: participation 11.1 and unemployment 8.0 give a worker ratio of 10.2, published 9.1
  - quarterly, 2019, Q2, Assam, urban, male, 15 years and above: inconsistent: participation 72.9 and unemployment 10.5 give a worker ratio of 65.2, published 66.1
  - quarterly, 2019, Q2, Assam, urban, male, All ages: inconsistent: participation 56.6 and unemployment 10.4 give a worker ratio of 50.7, published 51.4
  - quarterly, 2019, Q2, Bihar, urban, female, 15 years and above: inconsistent: participation 6.6 and unemployment 12.5 give a worker ratio of 5.8, published 6.1
  - quarterly, 2019, Q2, Bihar, urban, male, 15 years and above: inconsistent: participation 69.3 and unemployment 7.5 give a worker ratio of 64.1, published 62.1
  - quarterly, 2019, Q2, Bihar, urban, male, All ages: inconsistent: participation 47.9 and unemployment 7.7 give a worker ratio of 44.2, published 42.9
  - quarterly, 2019, Q2, Bihar, urban, person, 15 years and above: inconsistent: participation 39.0 and unemployment 8.7 give a worker ratio of 35.6, published 35.0
  - quarterly, 2019, Q2, Chhattisgarh, urban, male, 15 years and above: inconsistent: participation 75.7 and unemployment 11.0 give a worker ratio of 67.4, published 70.0
  - quarterly, 2019, Q2, Chhattisgarh, urban, male, All ages: inconsistent: participation 55.6 and unemployment 11.0 give a worker ratio of 49.5, published 51.3
  - quarterly, 2019, Q2, Chhattisgarh, urban, person, 15 years and above: inconsistent: participation 48.7 and unemployment 11.1 give a worker ratio of 43.3, published 44.5
  - quarterly, 2019, Q2, Delhi, urban, female, 15 years and above: inconsistent: participation 17.9 and unemployment 1.7 give a worker ratio of 17.6, published 15.9
  - quarterly, 2019, Q2, Delhi, urban, female, All ages: inconsistent: participation 13.7 and unemployment 1.6 give a worker ratio of 13.5, published 12.2
  - quarterly, 2019, Q2, Delhi, urban, male, 15 years and above: inconsistent: participation 72.7 and unemployment 3.3 give a worker ratio of 70.3, published 64.7
  - quarterly, 2019, Q2, Delhi, urban, male, All ages: inconsistent: participation 55.6 and unemployment 3.3 give a worker ratio of 53.8, published 49.5
  - quarterly, 2019, Q2, Delhi, urban, person, 15 years and above: inconsistent: participation 48.4 and unemployment 3.0 give a worker ratio of 46.9, published 43.0
  - quarterly, 2019, Q2, Gujarat, urban, female, 15 years and above: inconsistent: participation 15.9 and unemployment 10.4 give a worker ratio of 14.2, published 15.6
  - quarterly, 2019, Q2, Gujarat, urban, female, All ages: inconsistent: participation 13.0 and unemployment 10.4 give a worker ratio of 11.6, published 12.8
  - quarterly, 2019, Q2, Gujarat, urban, male, 15 years and above: inconsistent: participation 77.2 and unemployment 11.8 give a worker ratio of 68.1, published 74.7
  - quarterly, 2019, Q2, Gujarat, urban, male, All ages: inconsistent: participation 60.2 and unemployment 11.7 give a worker ratio of 53.2, published 58.2
  - quarterly, 2019, Q2, Gujarat, urban, person, 15 years and above: inconsistent: participation 47.3 and unemployment 11.6 give a worker ratio of 41.8, published 45.9
  - quarterly, 2019, Q2, Haryana, urban, female, 15 years and above: inconsistent: participation 17.5 and unemployment 13.0 give a worker ratio of 15.2, published 15.7
  - quarterly, 2019, Q2, Haryana, urban, male, 15 years and above: inconsistent: participation 73.8 and unemployment 9.1 give a worker ratio of 67.1, published 65.1
  - quarterly, 2019, Q2, Haryana, urban, male, All ages: inconsistent: participation 56.9 and unemployment 9.0 give a worker ratio of 51.8, published 50.2
  - quarterly, 2019, Q2, Haryana, urban, person, 15 years and above: inconsistent: participation 47.5 and unemployment 10.0 give a worker ratio of 42.8, published 42.0
  - quarterly, 2019, Q2, Himachal Pradesh, urban, female, 15 years and above: inconsistent: participation 25.2 and unemployment 30.1 give a worker ratio of 17.6, published 21.9
  - quarterly, 2019, Q2, Himachal Pradesh, urban, female, All ages: inconsistent: participation 20.6 and unemployment 29.7 give a worker ratio of 14.5, published 17.9
  - quarterly, 2019, Q2, Himachal Pradesh, urban, male, 15 years and above: inconsistent: participation 73.3 and unemployment 6.4 give a worker ratio of 68.6, published 66.7
  - quarterly, 2019, Q2, Himachal Pradesh, urban, male, All ages: inconsistent: participation 56.6 and unemployment 6.4 give a worker ratio of 53.0, published 51.5
  - quarterly, 2019, Q2, Himachal Pradesh, urban, person, 15 years and above: inconsistent: participation 50.8 and unemployment 10.9 give a worker ratio of 45.3, published 45.7
  - quarterly, 2019, Q2, Jammu & Kashmir, urban, female, 15 years and above: inconsistent: participation 18.2 and unemployment 8.8 give a worker ratio of 16.6, published 12.8
  - quarterly, 2019, Q2, Jammu & Kashmir, urban, female, All ages: inconsistent: participation 14.6 and unemployment 8.7 give a worker ratio of 13.3, published 10.2
  - quarterly, 2019, Q2, Jammu & Kashmir, urban, male, 15 years and above: inconsistent: participation 72.1 and unemployment 8.7 give a worker ratio of 65.8, published 67.5
  - quarterly, 2019, Q2, Jammu & Kashmir, urban, male, All ages: inconsistent: participation 56.4 and unemployment 8.9 give a worker ratio of 51.4, published 52.8
  - quarterly, 2019, Q2, Jammu & Kashmir, urban, person, 15 years and above: inconsistent: participation 46.1 and unemployment 8.7 give a worker ratio of 42.1, published 41.1
  - quarterly, 2019, Q2, Jharkhand, urban, female, 15 years and above: inconsistent: participation 10.7 and unemployment 4.3 give a worker ratio of 10.2, published 9.8
  - quarterly, 2019, Q2, Jharkhand, urban, female, All ages: inconsistent: participation 8.4 and unemployment 4.3 give a worker ratio of 8.0, published 7.7
  - quarterly, 2019, Q2, Jharkhand, urban, male, 15 years and above: inconsistent: participation 67.9 and unemployment 4.2 give a worker ratio of 65.0, published 62.0
  - quarterly, 2019, Q2, Jharkhand, urban, male, All ages: inconsistent: participation 51.8 and unemployment 4.3 give a worker ratio of 49.6, published 47.2
  - quarterly, 2019, Q2, Jharkhand, urban, person, 15 years and above: inconsistent: participation 38.6 and unemployment 4.2 give a worker ratio of 37.0, published 35.3
  - quarterly, 2019, Q2, Karnataka, urban, female, 15 years and above: inconsistent: participation 19.8 and unemployment 22.2 give a worker ratio of 15.4, published 18.9
  - quarterly, 2019, Q2, Karnataka, urban, female, All ages: inconsistent: participation 15.5 and unemployment 22.2 give a worker ratio of 12.1, published 14.8
  - quarterly, 2019, Q2, Karnataka, urban, male, 15 years and above: inconsistent: participation 75.7 and unemployment 8.6 give a worker ratio of 69.2, published 72.6
  - quarterly, 2019, Q2, Karnataka, urban, male, All ages: inconsistent: participation 57.9 and unemployment 8.6 give a worker ratio of 52.9, published 55.5
  - quarterly, 2019, Q2, Karnataka, urban, person, 15 years and above: inconsistent: participation 48.5 and unemployment 12.8 give a worker ratio of 42.3, published 46.5
  - quarterly, 2019, Q2, Kerala, urban, female, 15 years and above: inconsistent: participation 26.2 and unemployment 11.6 give a worker ratio of 23.2, published 20.4
  - quarterly, 2019, Q2, Kerala, urban, female, All ages: inconsistent: participation 21.4 and unemployment 11.6 give a worker ratio of 18.9, published 16.6
  - quarterly, 2019, Q2, Kerala, urban, male, 15 years and above: inconsistent: participation 70.2 and unemployment 13.0 give a worker ratio of 61.1, published 64.1
  - quarterly, 2019, Q2, Kerala, urban, male, All ages: inconsistent: participation 55.2 and unemployment 13.1 give a worker ratio of 48.0, published 50.5
  - quarterly, 2019, Q2, Madhya Pradesh, urban, male, 15 years and above: inconsistent: participation 72.3 and unemployment 6.5 give a worker ratio of 67.6, published 62.8
  - and 79 more (see the CSV)
- Allowed (2898): Until December 2026, MoSPI's data service gave 14 states (Jammu & Kashmir to West Bengal, in alphabetical order) each other's quarterly figures from October-December 2020 to April-June 2025, and each other's participation in July-September 2025 (January-March 2025 was not published): MoSPI's bulletins have, for example, Jharkhand's participation where the service had Jammu & Kashmir's. It now serves participation with the right states, but no longer the worker ratio and unemployment to 2024, which are kept from the earlier download for All India and the other states. These states' combinations are left out; the site does not show quarterly figures by state. Cases:
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, female, 15 years and above
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, female, 15-29 years
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, female, All ages
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, male, 15 years and above
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, male, 15-29 years
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, male, All ages
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, person, 15 years and above
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, person, 15-29 years
  - quarterly, 2020, Q4, Jammu & Kashmir, urban, person, All ages
  - quarterly, 2020, Q4, Jharkhand, urban, female, 15 years and above
  - quarterly, 2020, Q4, Jharkhand, urban, female, 15-29 years
  - quarterly, 2020, Q4, Jharkhand, urban, female, All ages
  - quarterly, 2020, Q4, Jharkhand, urban, male, 15 years and above
  - quarterly, 2020, Q4, Jharkhand, urban, male, 15-29 years
  - quarterly, 2020, Q4, Jharkhand, urban, male, All ages
  - quarterly, 2020, Q4, Jharkhand, urban, person, 15 years and above
  - quarterly, 2020, Q4, Jharkhand, urban, person, 15-29 years
  - quarterly, 2020, Q4, Jharkhand, urban, person, All ages
  - quarterly, 2020, Q4, Karnataka, urban, female, 15 years and above
  - quarterly, 2020, Q4, Karnataka, urban, female, 15-29 years
  - quarterly, 2020, Q4, Karnataka, urban, female, All ages
  - quarterly, 2020, Q4, Karnataka, urban, male, 15 years and above
  - quarterly, 2020, Q4, Karnataka, urban, male, 15-29 years
  - quarterly, 2020, Q4, Karnataka, urban, male, All ages
  - quarterly, 2020, Q4, Karnataka, urban, person, 15 years and above
  - quarterly, 2020, Q4, Karnataka, urban, person, 15-29 years
  - quarterly, 2020, Q4, Karnataka, urban, person, All ages
  - quarterly, 2020, Q4, Kerala, urban, female, 15 years and above
  - quarterly, 2020, Q4, Kerala, urban, female, 15-29 years
  - quarterly, 2020, Q4, Kerala, urban, female, All ages
  - quarterly, 2020, Q4, Kerala, urban, male, 15 years and above
  - quarterly, 2020, Q4, Kerala, urban, male, 15-29 years
  - quarterly, 2020, Q4, Kerala, urban, male, All ages
  - quarterly, 2020, Q4, Kerala, urban, person, 15 years and above
  - quarterly, 2020, Q4, Kerala, urban, person, 15-29 years
  - quarterly, 2020, Q4, Kerala, urban, person, All ages
  - quarterly, 2020, Q4, Madhya Pradesh, urban, female, 15 years and above
  - quarterly, 2020, Q4, Madhya Pradesh, urban, female, 15-29 years
  - quarterly, 2020, Q4, Madhya Pradesh, urban, female, All ages
  - quarterly, 2020, Q4, Madhya Pradesh, urban, male, 15 years and above
  - quarterly, 2020, Q4, Madhya Pradesh, urban, male, 15-29 years
  - quarterly, 2020, Q4, Madhya Pradesh, urban, male, All ages
  - quarterly, 2020, Q4, Madhya Pradesh, urban, person, 15 years and above
  - quarterly, 2020, Q4, Madhya Pradesh, urban, person, 15-29 years
  - quarterly, 2020, Q4, Madhya Pradesh, urban, person, All ages
  - quarterly, 2020, Q4, Maharashtra, urban, female, 15 years and above
  - quarterly, 2020, Q4, Maharashtra, urban, female, 15-29 years
  - quarterly, 2020, Q4, Maharashtra, urban, female, All ages
  - quarterly, 2020, Q4, Maharashtra, urban, male, 15 years and above
  - quarterly, 2020, Q4, Maharashtra, urban, male, 15-29 years
  - quarterly, 2020, Q4, Maharashtra, urban, male, All ages
  - quarterly, 2020, Q4, Maharashtra, urban, person, 15 years and above
  - quarterly, 2020, Q4, Maharashtra, urban, person, 15-29 years
  - quarterly, 2020, Q4, Maharashtra, urban, person, All ages
  - quarterly, 2020, Q4, Odisha, urban, female, 15 years and above
  - quarterly, 2020, Q4, Odisha, urban, female, 15-29 years
  - quarterly, 2020, Q4, Odisha, urban, female, All ages
  - quarterly, 2020, Q4, Odisha, urban, male, 15 years and above
  - quarterly, 2020, Q4, Odisha, urban, male, 15-29 years
  - quarterly, 2020, Q4, Odisha, urban, male, All ages
  - and 2838 more (see the CSV)
- Within 0.3 points, shown: annual, 2025, Jammu & Kashmir, urban, person, 15-29 years, PS+SS: participation 46.4, unemployment 25.9, worker ratio 34.2 (0.18 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Bihar, urban, female, All ages: participation 4.8, unemployment 12.5, worker ratio 4.4 (0.20 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Chhattisgarh, urban, female, 15 years and above: participation 22.2, unemployment 11.3, worker ratio 19.4 (0.29 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Chhattisgarh, urban, female, All ages: participation 16.7, unemployment 11.0, worker ratio 14.7 (0.16 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Haryana, urban, female, All ages: participation 13.7, unemployment 13.0, worker ratio 12.2 (0.28 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Punjab, urban, female, All ages: participation 14.7, unemployment 14.0, worker ratio 12.9 (0.26 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Telangana, urban, male, 15 years and above: participation 72.7, unemployment 9.3, worker ratio 65.7 (0.24 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Uttar Pradesh, urban, female, All ages: participation 7.0, unemployment 5.2, worker ratio 6.4 (0.24 points off)
- Within 0.3 points, shown: quarterly, 2019, Q2, Uttarakhand, urban, person, 15 years and above: participation 44.4, unemployment 11.2, worker ratio 39.2 (0.23 points off)
- Within 0.3 points, shown: quarterly, 2019, Q3, All India, urban, female, 15 years and above: participation 20.3, unemployment 9.7, worker ratio 18.1 (0.23 points off)
- Within 0.3 points, shown: quarterly, 2020, Q1, Andhra Pradesh, urban, person, 15-29 years: participation 39.4, unemployment 33.1, worker ratio 26.5 (0.14 points off)
- Within 0.3 points, shown: quarterly, 2020, Q2, Kerala, urban, male, 15-29 years: participation 51.9, unemployment 45.5, worker ratio 28.4 (0.11 points off)
- Within 0.3 points, shown: quarterly, 2021, Q1, All India, urban, female, 15 years and above: participation 21.2, unemployment 11.0, worker ratio 18.7 (0.17 points off)
- Within 0.3 points, shown: quarterly, 2021, Q2, All India, urban, male, All ages: participation 57.0, unemployment 12.2, worker ratio 50.3 (0.25 points off)

## ✅ Jobs: each quarter's All-India rates are close to the average of its months
486 checks, 0 failures.


## ✅ Jobs: men's and women's All-India figures are not swapped
745 checks, 0 failures.


## ✅ Jobs: All India's shares of workers by industry are not swapped
336 checks, 0 failures.


## ✅ Jobs: persons lie between men and women, rural + urban between rural and urban
63628 checks, 0 failures.


## ✅ Jobs: shares of workers add up to 100%
9933 checks, 0 failures.

- Allowed (19): Chandigarh has almost no rural population. MoSPI publishes its rural figures as 'NaN' or as zeros in every category; they are treated as not published. Cases:
  - annual broad_industry_work: 2024, Chandigarh, rural, female, CWS
  - annual broad_industry_work: 2024, Chandigarh, rural, male, CWS
  - annual broad_industry_work: 2024, Chandigarh, rural, person, CWS
  - annual broad_industry_work: 2025, Chandigarh, rural, female, CWS
  - annual broad_industry_work: 2025, Chandigarh, rural, male, CWS
  - annual broad_industry_work: 2025, Chandigarh, rural, person, CWS
  - annual broad_status_employment: 2024, Chandigarh, rural, female, PS+SS
  - annual broad_status_employment: 2024, Chandigarh, rural, male, PS+SS
  - annual broad_status_employment: 2024, Chandigarh, rural, person, PS+SS
  - annual broad_status_employment: 2025, Chandigarh, rural, female, CWS
  - annual broad_status_employment: 2025, Chandigarh, rural, female, PS+SS
  - annual broad_status_employment: 2025, Chandigarh, rural, male, CWS
  - annual broad_status_employment: 2025, Chandigarh, rural, male, PS+SS
  - annual broad_status_employment: 2025, Chandigarh, rural, person, CWS
  - annual broad_status_employment: 2025, Chandigarh, rural, person, PS+SS
  - annual enterprise_type: 2024, Chandigarh, rural, male, PS+SS
  - annual enterprise_type: 2025, Chandigarh, rural, female, PS+SS
  - annual enterprise_type: 2025, Chandigarh, rural, male, PS+SS
  - annual enterprise_type: 2025, Chandigarh, rural, person, PS+SS
- Allowed (1): MoSPI's data service has no figure for one or more of this breakdown's categories here (named in each case), so the shares it has add up to less than 100%. Cases:
  - annual broad_industry_work: 2025, Andhra Pradesh, rural + urban, person, CWS: shares add up to 75.2%; no figure for secondary sector (Div. 05-43 of NIC 2008)
- Allowed (18): MoSPI's data service returns All-India shares of workers by type of work (self-employed, regular, casual) that do not add up to 100% (for example 0.3%, 0.4%, 0.6% and 0.6% for women in 2022), while every state's shares do. The All-India figures are not used; the site shows this breakdown by state. Cases:
  - annual broad_status_employment: 2025, All India, rural, female, CWS: all self-employed 71.3 ≠ 36.6 + 33.8
  - annual broad_status_employment: 2025, All India, rural, female, CWS: shares add up to 99.2%
  - annual broad_status_employment: 2025, All India, rural, male, CWS: all self-employed 56.9 ≠ 46.0 + 9.4
  - annual broad_status_employment: 2025, All India, rural, male, CWS: shares add up to 98.5%
  - annual broad_status_employment: 2025, All India, rural, person, CWS: all self-employed 61.8 ≠ 42.8 + 17.7
  - annual broad_status_employment: 2025, All India, rural, person, CWS: shares add up to 98.7%
  - annual broad_status_employment: 2025, All India, rural + urban, female, CWS: all self-employed 63.5 ≠ 33.9 + 28.7
  - annual broad_status_employment: 2025, All India, rural + urban, female, CWS: shares add up to 99.1%
  - annual broad_status_employment: 2025, All India, rural + urban, male, CWS: all self-employed 51.4 ≠ 42.3 + 7.8
  - annual broad_status_employment: 2025, All India, rural + urban, male, CWS: shares add up to 98.7%
  - annual broad_status_employment: 2025, All India, rural + urban, person, CWS: all self-employed 55.2 ≠ 39.7 + 14.3
  - annual broad_status_employment: 2025, All India, rural + urban, person, CWS: shares add up to 98.8%
  - annual broad_status_employment: 2025, All India, urban, female, CWS: all self-employed 37.9 ≠ 25.3 + 11.6
  - annual broad_status_employment: 2025, All India, urban, female, CWS: shares add up to 99.0%
  - annual broad_status_employment: 2025, All India, urban, male, CWS: all self-employed 40.0 ≠ 34.4 + 4.4
  - annual broad_status_employment: 2025, All India, urban, male, CWS: shares add up to 98.9%
  - annual broad_status_employment: 2025, All India, urban, person, CWS: all self-employed 39.5 ≠ 32.2 + 6.1
  - annual broad_status_employment: 2025, All India, urban, person, CWS: shares add up to 98.9%
- Allowed (533): For 2025 in current weekly status (CWS), MoSPI's 'all self-employed' share is not the sum of its two parts (own-account workers and helpers) in most states, and the shares add up to less than 100%. The site uses the usual status (PS+SS) figures, where they add up. Cases:
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, female, CWS: all self-employed 71.8 ≠ 8.1 + 60.9
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, female, CWS: shares add up to 97.1%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, male, CWS: all self-employed 58.5 ≠ 45.4 + 10.4
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, male, CWS: shares add up to 97.4%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, person, CWS: all self-employed 63.6 ≠ 31.0 + 29.9
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural, person, CWS: shares add up to 97.2%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, female, CWS: all self-employed 60.0 ≠ 15.2 + 41.3
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, female, CWS: shares add up to 96.4%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, male, CWS: all self-employed 47.5 ≠ 38.2 + 6.5
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, male, CWS: shares add up to 97.2%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, person, CWS: all self-employed 51.9 ≠ 30.2 + 18.6
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, rural + urban, person, CWS: shares add up to 96.9%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, female, CWS: all self-employed 38.8 ≠ 28.0 + 5.9
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, female, CWS: shares add up to 95.2%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, male, CWS: all self-employed 34.6 ≠ 29.7 + 2.0
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, male, CWS: shares add up to 97.1%
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, person, CWS: all self-employed 35.8 ≠ 29.2 + 3.2
  - annual broad_status_employment: 2025, Andaman & Nicobar Islands, urban, person, CWS: shares add up to 96.6%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, female, CWS: all self-employed 48.4 ≠ 23.7 + 22.3
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, female, CWS: shares add up to 97.7%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, male, CWS: all self-employed 54.0 ≠ 45.0 + 5.2
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, male, CWS: shares add up to 96.2%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, person, CWS: all self-employed 51.9 ≠ 37.0 + 11.6
  - annual broad_status_employment: 2025, Andhra Pradesh, rural, person, CWS: shares add up to 96.7%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, female, CWS: all self-employed 46.0 ≠ 23.7 + 20.1
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, female, CWS: shares add up to 97.8%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, male, CWS: all self-employed 48.2 ≠ 40.7 + 4.3
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, male, CWS: shares add up to 96.8%
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, person, CWS: all self-employed 47.4 ≠ 34.7 + 9.9
  - annual broad_status_employment: 2025, Andhra Pradesh, rural + urban, person, CWS: shares add up to 97.2%
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, female, CWS: all self-employed 39.8 ≠ 23.7 + 14.4
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, female, CWS: shares add up to 98.3%
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, male, CWS: all self-employed 36.9 ≠ 32.3 + 2.6
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, male, CWS: shares add up to 97.9%
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, person, CWS: all self-employed 37.8 ≠ 29.6 + 6.2
  - annual broad_status_employment: 2025, Andhra Pradesh, urban, person, CWS: shares add up to 98.0%
  - annual broad_status_employment: 2025, Assam, rural, female, CWS: all self-employed 75.8 ≠ 56.1 + 19.4
  - annual broad_status_employment: 2025, Assam, rural, female, CWS: shares add up to 99.7%
  - annual broad_status_employment: 2025, Assam, rural, male, CWS: all self-employed 50.9 ≠ 45.3 + 4.8
  - annual broad_status_employment: 2025, Assam, rural, male, CWS: shares add up to 99.2%
  - annual broad_status_employment: 2025, Assam, rural, person, CWS: all self-employed 59.3 ≠ 49.0 + 9.7
  - annual broad_status_employment: 2025, Assam, rural, person, CWS: shares add up to 99.4%
  - annual broad_status_employment: 2025, Assam, rural + urban, female, CWS: all self-employed 73.0 ≠ 54.3 + 18.4
  - annual broad_status_employment: 2025, Assam, rural + urban, female, CWS: shares add up to 99.7%
  - annual broad_status_employment: 2025, Assam, rural + urban, male, CWS: all self-employed 50.4 ≠ 44.9 + 4.7
  - annual broad_status_employment: 2025, Assam, rural + urban, male, CWS: shares add up to 99.2%
  - annual broad_status_employment: 2025, Assam, rural + urban, person, CWS: all self-employed 57.8 ≠ 48.0 + 9.2
  - annual broad_status_employment: 2025, Assam, rural + urban, person, CWS: shares add up to 99.3%
  - annual broad_status_employment: 2025, Assam, urban, female, CWS: all self-employed 44.9 ≠ 36.0 + 8.0
  - annual broad_status_employment: 2025, Assam, urban, female, CWS: shares add up to 99.1%
  - annual broad_status_employment: 2025, Assam, urban, male, CWS: all self-employed 46.8 ≠ 41.9 + 4.0
  - annual broad_status_employment: 2025, Assam, urban, male, CWS: shares add up to 99.1%
  - annual broad_status_employment: 2025, Assam, urban, person, CWS: all self-employed 46.3 ≠ 40.4 + 5.0
  - annual broad_status_employment: 2025, Assam, urban, person, CWS: shares add up to 99.1%
  - annual broad_status_employment: 2025, Bihar, rural, female, CWS: all self-employed 82.1 ≠ 40.9 + 40.9
  - annual broad_status_employment: 2025, Bihar, rural, female, CWS: shares add up to 99.7%
  - annual broad_status_employment: 2025, Bihar, rural, male, CWS: all self-employed 58.4 ≠ 49.8 + 8.2
  - annual broad_status_employment: 2025, Bihar, rural, male, CWS: shares add up to 99.5%
  - annual broad_status_employment: 2025, Bihar, rural, person, CWS: all self-employed 64.6 ≠ 47.4 + 16.8
  - annual broad_status_employment: 2025, Bihar, rural, person, CWS: shares add up to 99.6%
  - and 473 more (see the CSV)
- Not shown on the site: quarterly nic_group: 2020 Q1, Kerala, urban, male, : shares add up to 89.9%
- Not shown on the site: quarterly nic_group: 2020 Q2, Telangana, urban, female, : shares add up to 743.7%
- Not shown on the site: quarterly nic_group: 2021 Q2, Andhra Pradesh, urban, person, : shares add up to 85.5%
- Not shown on the site: quarterly nic_group: 2021 Q2, Bihar, urban, male, : shares add up to 2633.4%
- Not shown on the site: quarterly nic_group: 2021 Q2, Chhattisgarh, urban, male, : shares add up to 2264.1%
- Not shown on the site: quarterly nic_group: 2021 Q3, All India, urban, male, : shares add up to 97.9%
- Not shown on the site: quarterly nic_group: 2021 Q3, Chhattisgarh, urban, person, : shares add up to 2217.6%
- Not shown on the site: quarterly nic_group: 2021 Q4, All India, urban, male, : shares add up to 416.8%
- Not shown on the site: quarterly nic_group: 2021 Q4, All India, urban, person, : shares add up to 153.1%
- Not shown on the site: quarterly nic_group: 2022 Q3, All India, urban, female, : shares add up to 96.7%
- Not shown on the site: quarterly nic_group: 2022 Q3, All India, urban, person, : shares add up to 3203.6%

## ✅ Prices (CPI): inflation reproduced from the index a year earlier
26593 checks, 0 failures.


## ✅ Prices (CPI): combined index lies between rural and urban
9602 checks, 0 failures.


## ✅ Prices (CPI): no month missing
192 checks, 0 failures.

- Months covered: 2013-01 to 2025-12.
- Gap, shown as a gap: CPI general index, Andaman & Nicobar Islands, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Andaman & Nicobar Islands, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Andaman & Nicobar Islands, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Andhra Pradesh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Andhra Pradesh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Andhra Pradesh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Arunachal Pradesh, Combined: no index for 146 months (2013-01, 2013-02, 2013-03, 2013-04, 2013-05, 2013-06 …)
- Gap, shown as a gap: CPI general index, Arunachal Pradesh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Arunachal Pradesh, Urban: no index for 155 months (2013-01, 2013-02, 2013-03, 2013-04, 2013-05, 2013-06 …)
- Gap, shown as a gap: CPI general index, Assam, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Assam, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Assam, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Bihar, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Bihar, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Bihar, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chandigarh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chandigarh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chandigarh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chhattisgarh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chhattisgarh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Chhattisgarh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Dadra & Nagar Haveli, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Dadra & Nagar Haveli, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Dadra & Nagar Haveli, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Daman & Diu, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Daman & Diu, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Daman & Diu, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Delhi, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Delhi, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Delhi, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Goa, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Goa, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Goa, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Gujarat, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Gujarat, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Gujarat, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Haryana, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Haryana, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Haryana, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Himachal Pradesh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Himachal Pradesh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Himachal Pradesh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jammu & Kashmir, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jammu & Kashmir, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jammu & Kashmir, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jharkhand, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jharkhand, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Jharkhand, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Karnataka, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Karnataka, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Karnataka, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Kerala, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Kerala, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Kerala, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Lakshadweep, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Lakshadweep, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Lakshadweep, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Madhya Pradesh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Madhya Pradesh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Madhya Pradesh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Maharashtra, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Maharashtra, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Maharashtra, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Manipur, Combined: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Manipur, Rural: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Manipur, Urban: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Meghalaya, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Meghalaya, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Meghalaya, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Mizoram, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Mizoram, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Mizoram, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Nagaland, Combined: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Nagaland, Rural: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Nagaland, Urban: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Odisha, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Odisha, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Odisha, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Puducherry, Combined: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Puducherry, Rural: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Puducherry, Urban: no index for 3 months (2020-04, 2020-05, 2020-06)
- Gap, shown as a gap: CPI general index, Punjab, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Punjab, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Punjab, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Rajasthan, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Rajasthan, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Rajasthan, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Sikkim, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Sikkim, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Sikkim, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tamil Nadu, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tamil Nadu, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tamil Nadu, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Telangana, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Telangana, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Telangana, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tripura, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tripura, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Tripura, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttar Pradesh, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttar Pradesh, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttar Pradesh, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttarakhand, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttarakhand, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, Uttarakhand, Urban: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, West Bengal, Combined: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, West Bengal, Rural: no index for 2 months (2020-04, 2020-05)
- Gap, shown as a gap: CPI general index, West Bengal, Urban: no index for 2 months (2020-04, 2020-05)

## ✅ Prices (CPI for farm and rural labourers): inflation reproduced from the index
2484 checks, 0 failures.

- Index published as 0.00, treated as not compiled: Delhi (AL, base 2019).

## ✅ Household spending (HCES): classes and categories add up
1888 checks, 0 failures.

- Allowed (6): In MoSPI's data service, the spending by item category filed under these states (rural, 2022-23, without imputation) does not add up to the state's own average spending; it appears to be other states' figures (Goa's categories add up to Andhra Pradesh's average, Haryana's to Assam's, Himachal Pradesh's to Bihar's, Jharkhand's to Chhattisgarh's). The category breakdown (rupees and shares) for these cells is left out of the site; the average itself is shown. Cases:
  - 2022-23, Goa, Rural, Without Imputation: spending by category adds up to ₹4,870, but average spending for this cell is ₹7,367
  - 2022-23, Gujarat, Rural, Without Imputation: spending by category adds up to ₹5,276, but average spending for this cell is ₹3,798
  - 2022-23, Haryana, Rural, Without Imputation: spending by category adds up to ₹3,432, but average spending for this cell is ₹4,859
  - 2022-23, Himachal Pradesh, Rural, Without Imputation: spending by category adds up to ₹3,384, but average spending for this cell is ₹5,561
  - 2022-23, Jharkhand, Rural, Without Imputation: spending by category adds up to ₹2,466, but average spending for this cell is ₹2,763
  - 2022-23, Karnataka, Rural, Without Imputation: spending by category adds up to ₹6,576, but average spending for this cell is ₹4,397

## ✅ Household spending: overall (rural + urban) averages
150 checks, 0 failures.

- Overall average = (rural persons × rural average + urban persons × urban average) ÷ all persons, with persons from Table A2 of MoSPI's HCES report; food's share is weighted by each area's total spending.

## ✅ RBI state tables: every table read
11 checks, 0 failures.

- Edition: 2025-26. Tables 8, 9, 19, 20, 21, 22, 108, 112, 113, 114, 115.

## ✅ RBI state inflation agrees with MoSPI's consumer price indices
326 checks, 0 failures.

- Allowed (70): MoSPI published no state index for April and May 2020 (the lockdown; June too for Manipur, Nagaland and Puducherry), so 2020-21, and 2021-22 compared with it, lack months. RBI's notes say it used fewer months for those years. Not compared. Cases:
  - Andaman & Nicobar Islands 2020-21
  - Andaman & Nicobar Islands 2021-22
  - Andhra Pradesh 2020-21
  - Andhra Pradesh 2021-22
  - Assam 2020-21
  - Assam 2021-22
  - and 64 more state-years
- 2025-26 is compared over 9 months (April to December), as the handbook averages it (its note 5).
- From January 2026 the index is the base-2024 series from MoSPI's press releases (each state as first published), chained to base 2012 with its year-on-year inflation; 0 comparisons use chained months.

## ✅ RBI state tables: totals lie within their parts
960 checks, 0 failures.

- Unemployment: the overall rate lies between men's and women's (published per thousand, so within 1). Rural wages: the All-India average lies within the range of the states' averages.

## ✅ RBI state GDP and income per person: current and constant prices agree
1428 checks, 0 failures.

- Base year 2011-12: current = constant prices; later years: current ≥ constant; GSDP ÷ per capita NSDP (population × GSDP/NSDP) within 25% at current and constant prices.

## ✅ Prices, new series (base 2024): every release read in full
11 checks, 0 failures.

- Allowed (1): MoSPI's press release page prints this figure with a stray backtick (for example '109.`39'). It is read as missing and the rest of its row is kept; the next month's release repeats it as final, and that figure is used. Cases:
  - 2026-07: summary table, cfpi index: not a number as printed, read as missing: ['109.`39']

## ✅ Prices, new series: headline, summary and annexures agree
11 checks, 0 failures.


## ✅ Prices, new series: inflation reproduced from the index a year earlier
183 checks, 0 failures.

- Indices are printed to two decimals but compiled unrounded, so a difference of up to 0.03 points is allowed.

## ✅ Prices, new series: combined index lies between rural and urban
1182 checks, 0 failures.


## ✅ Prices, new series: only provisional figures are revised
158 checks, 0 failures.

- Provisional figure revised: 2026-02 in the 2026-02 release [104.74, 104.37, 104.57, 3.37, 3.02, 3.21] vs latest [104.74, 104.36, 104.57, 3.37, 3.02, 3.21]
- Provisional figure revised: 2026-03 in the 2026-03 release [105.01, 104.62, 104.84, 3.63, 3.11, 3.4] vs latest [105.02, 104.62, 104.84, 3.63, 3.11, 3.4]
- Provisional figure revised: 2026-08 in the 2026-08 release [109.27, 108.07, 108.74, 5.23, 4.31, 4.82] vs latest [109.28, 108.07, 108.74, 5.24, 4.31, 4.83]
- Provisional figure revised: 2026-10 in the 2026-10 release [110.73, 109.22, 110.05, 6.63, 5.41, 6.09] vs latest [110.73, 109.22, 110.06, 6.63, 5.42, 6.09]

## ✅ Prices, new series: linking factor = 2025 average, new base ÷ old base
3 checks, 0 failures.

- Published factors {'Rural': 0.5222, 'Urban': 0.532, 'Combined': 0.5267}; old-base indices from MoSPI's data service, new-base from the press releases.

## ✅ Prices, new series: release page tables match the PDF
10 checks, 0 failures.

- 2026-06: no PDF attached to the release; page only

## ✅ Text in the data: no '<', '>' or control characters
1390 checks, 0 failures.

- Every key and text value (each distinct text counted once) in cpi.csv, cpi2024.csv, cpialrl.csv, hces.csv, hces_overall.csv, jobs_prices.json, plfs_conditions.csv, plfs_earnings.csv, plfs_rates.csv, plfs_workers.csv, rbi_states.csv, sources.csv.
