# Data validation report

How Indians spend their day (MoSPI's Time Use Survey) and India's population by age and state (official projections). Every check is described in people/pipeline/people_pipeline/checks.py.

**Result: PASSED** (27986 checks, 0 failures)

## ✅ Every source is read in full
13477 checks, 0 failures.


## ✅ Time use: a day adds up to 24 hours
3545 checks, 0 failures.


## ✅ Time use: totals lie between their parts
8080 checks, 0 failures.


## ✅ Time use: agrees with MoSPI's press release
45 checks, 0 failures.


## ✅ Time use: men and women are not swapped
36 checks, 0 failures.


## ✅ Population: states add up to India and change smoothly
1939 checks, 0 failures.


## ✅ Population: ages add up, and agree with the report's other tables
438 checks, 0 failures.


## ✅ Text in the data: no '<', '>' or control characters
426 checks, 0 failures.

- Every key and text value (each distinct text counted once) in people.json, population_ages.csv, population_states.csv, sources.csv, time_use.csv.
