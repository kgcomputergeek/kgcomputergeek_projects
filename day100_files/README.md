# Day 100 — Fatal Force: Deaths Involving Police in the United States

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/kgcomputergeek/kgcomputergeek_projects/blob/master/day100_files/Fatal_Force_Analysis.ipynb)

**Notebook:** [`Fatal_Force_Analysis.ipynb`](Fatal_Force_Analysis.ipynb). It shows with all charts on GitHub,
or click the badge to run it in Google Colab.

The course's copy of [The Washington Post's database](https://www.washingtonpost.com/graphics/investigations/police-shootings-database/)
of people killed by police in the US (**2,535 deaths, January 2015 – July 2017**), combined with 2015 US Census data
for each city: poverty rate, high school graduation rate, household income and racial makeup.

> Every row in this data is a person who died. The notebook **removes the names right after loading**,
> labels missing values as "unknown" instead of guessing, and points out what the data can't show.

## What I found

| Question | Answer |
|---|---|
| Highest / lowest poverty | **Mississippi (26.9%)** / **New Jersey (8.2%)** (average of each state's cities) |
| Lowest / highest high school graduation | **Texas (75.7%)** / **Massachusetts (92.4%)** |
| Poverty vs graduation | Strongly linked: **correlation −0.86** (more poverty, fewer graduates) |
| Men vs women | **96% were men** (2,428 vs 107) |
| Were people armed? | About **88% had a weapon or object** (55% a gun). **171 people (6.7%) were unarmed** |
| Age | Median **34**; **18% were under 25**. Black, Hispanic and Native American people killed were younger (median 29–31) than White people (38) |
| Race (known) | **51% White, 26% Black, 18% Hispanic**. Black Americans were about 13% of the population, so about **2× their share** |
| Top 10 cities | In **all 10**, Black residents were killed at more than their share of the city's population (1.1× to 2.9×) |
| Mental illness | **1 in 4 (25%)** showed signs of mental illness |
| Most deaths | **California (424), Texas (225), Florida (154)**: the most populated states, not the poorest |
| Over time | **No clear trend**: about 80 a month (991 in 2015, 963 in 2016) |

![Poverty and graduation rates by state on two axes](screenshots/poverty-vs-graduation.png)

![Share of people killed vs share of population, by race, in the top 10 cities](screenshots/race-ratio-top-cities.png)

![Map of police killings by state](screenshots/deaths-by-state-map.png)

The notebook has 18 charts, including: poverty and graduation by state, Seaborn jointplot and regression,
the racial makeup of each state, a donut chart by race, a box plot of age by manner of death and gender,
age distributions by race, and police killings per month.

## Files

| File | What |
|---|---|
| `Fatal_Force_Analysis.ipynb` | The finished notebook, saved with all outputs |
| `build_notebook.py` | Builds and runs the notebook (`python build_notebook.py`) |
| `Deaths_by_Police_US.csv` | The course's copy of the Washington Post data, without the `name` column |
| `Median_Household_Income_2015.csv`, `Pct_People_Below_Poverty_Level.csv`, `Pct_Over_25_Completed_High_School.csv`, `Share_of_Race_By_City.csv` | 2015 Census data by city |

## Limits of this data

- **State numbers are averages of cities, not people**: a town of 500 counts as much as Los Angeles.
- **Counts aren't rates.** Without populations for each city or state, more deaths in a place mostly means more people live there.
- **The race groups overlap.** The census counts Hispanic people of any race, so the city ratios are a rough comparison.
- With 15–39 deaths per city, a few cases can move a city's ratio a lot.

## Issues I ran into (and how I fixed them)

| Issue | Fix |
|---|---|
| The CSVs aren't UTF-8 (reading them crashed) | `encoding="windows-1252"`, like the starter notebook |
| Census tables use `-` and `(X)` for "no data" (201 poverty rows, 197 graduation rows, 1,853 income rows) | Turned them into `NaN` so they're **left out** of averages. The starter suggested 0, but 0% poverty would be wrong |
| Missing race (195), age (77), armed (9) and flee (65) values | Labelled them "Unknown" instead of guessing |
| Dates look like `02/01/15`, which could be February 1 | It's day/month/year (the data starts January 2, 2015), so I used `format="%d/%m/%y"` |
| Race codes are single letters (W, B, H, A, N, O) | Mapped them to full names |
| Names of people who died were in the data | Removed the `name` column from my copy of the CSV, the notebook drops it too if you load the original, and I checked no names appear in the saved notebook |
| Matching a city in the deaths data ("Los Angeles") with the census ("Los Angeles city") | Matched on state + the city name followed by " city" |
| The race comparison needed national numbers the dataset doesn't have | Used US Census QuickFacts (2016) and linked it |
| My first note said the city ratios were "2–4×" | The real range is 1.1× to 2.9×; fixed it after checking the output |

## How I tested it

`build_notebook.py` runs every cell from scratch (no errors, 18 charts). I checked each written finding against the
printed results, and searched the saved notebook for names from the raw data (none found).

## Resources I used

- The Day 100 assignment PDF and starter notebook
- [The Washington Post: Fatal Force database](https://www.washingtonpost.com/graphics/investigations/police-shootings-database/)
- [US Census QuickFacts (2016 population by race)](https://www.census.gov/quickfacts/fact/table/US/PST045216)
- [Seaborn `jointplot`](https://seaborn.pydata.org/generated/seaborn.jointplot.html) and [`lmplot`](https://seaborn.pydata.org/generated/seaborn.lmplot.html)
- [Plotly choropleth maps (US states)](https://plotly.com/python/choropleth-maps/) and [multiple axes](https://plotly.com/python/multiple-axes/)
