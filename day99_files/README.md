# Day 99 — Analyse and Visualise the Space Race 🚀

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/kgcomputergeek/kgcomputergeek_projects/blob/master/day99_files/Space_Race_Analysis.ipynb)

**Notebook:** [`Space_Race_Analysis.ipynb`](Space_Race_Analysis.ipynb). It shows with all charts on GitHub,
or click the badge to run it in Google Colab, where the charts are interactive.

Every space launch from **Sputnik (October 1957) to August 2020**: 4,323 launches by 56 organisations,
from the course's copy of [nextspaceflight.com](https://nextspaceflight.com/launches/) data.
**Bonus:** launches up to today (2021–2026), from the free [Launch Library 2 API](https://thespacedevs.com/llapi).

## What I found

| Question | Answer |
|---|---|
| Who launched the most? | **RVSN USSR** (Soviet Union): 1,777 launches, over 6× the next (Arianespace, 279) |
| How did missions go? | **89.7% succeeded**; 7.8% failed, 2.4% partly failed |
| Have launches gotten safer? | **Yes.** About 37% failed in 1957–1966; about 7% in 2011–2020 |
| How much does a launch cost? | Median **$62 million**. The most expensive: Energia ($5 billion), Saturn V ($1.16 billion) |
| Who spent the most? | **NASA, about $76 billion** (counting only launches that have a price) |
| Has the price changed? | Yes: highest in the early 1970s (Saturn V), down to about $57M on average by 2020 |
| Most and least popular months | **December (450)** and **January (268)** |
| Busiest year (course data) | **1971**, with 119 launches |
| Cold War (1957–1991) | **USSR 1,770 vs USA 662.** The USA launched more only in 1958–1962 |
| Who led recently? | **China (CASC)** led in 2018, 2019 and 2020 |
| Bonus: since 2020 | Launches more than doubled: about **160 in 2021 to 341 in 2025** (SpaceX's reusable Falcon 9 and Starlink) |

![Choropleth map of launches by country](screenshots/launches-map.png)

![Share of failed launches per year](screenshots/failure-rate.png)

![Launches per year from 2000 to 2026](screenshots/launches-to-2026.png)

The notebook has 21 charts, including: launches per organisation, active vs retired rockets, a sunburst
(country → organisation → result), money spent per organisation, launches month-on-month with a rolling average,
the top 10 organisations over time, USA vs USSR, and the leading country and organisation each year.

## Files

| File | What |
|---|---|
| `Space_Race_Analysis.ipynb` | The finished notebook, saved with all outputs |
| `build_notebook.py` | Builds and runs the notebook (`python build_notebook.py`) |
| `mission_launches.csv` | The course dataset (1957–Aug 2020) |
| `launches_2021_2026.csv` | Yearly launch counts from Launch Library 2, fetched Dec 27, 2026 |

## Issues I ran into (and how I fixed them)

| Issue | Fix |
|---|---|
| Two junk columns (`Unnamed: 0`, `Unnamed: 0.1`), and once they're gone, 1 duplicate row | Dropped both columns, then the duplicate |
| `Price` was text, some with commas (`"5,000.0"`), and 78% of launches have no price | Removed commas, converted to numbers; price charts use only priced launches and say so |
| Dates in two formats (with and without a time) | `pd.to_datetime(..., format="mixed")` |
| Some "countries" were really places: New Mexico, Yellow Sea, Barents Sea, Gran Canaria, a missile test site | Mapped them to the right country (the course's suggestions); Sea Launch's "Pacific Ocean" left off the maps |
| The choropleth needs 3-letter country codes | Used `iso3166` (`countries.get(name).alpha3`) with the official names (e.g. "Iran, Islamic Republic of") |
| After 1991, Russia's launches from Baikonur count as Kazakhstan, so the USA "leads" 1992–2017 | Explained it in the notebook instead of hiding it |
| The $5 billion Energia launches hid every other price | Log scales on the price charts |
| GitHub can't show interactive Plotly charts (they show as blank) | Charts are saved as images outside Colab, and stay interactive in Colab |
| The data stops in August 2020, and Next Spaceflight has no public API yet (their API page says it's still being planned) | Used The Space Devs' free Launch Library 2 API for 2021–2026, saved to a CSV so the notebook doesn't call the API every run |
| The course's link to Next Spaceflight's past launches (`/launches/past/?page=1`) now gives a 404 (the site changed) | Linked to their current Launches page instead (`nextspaceflight.com/launches/`) |
| My first notes had wrong numbers (e.g. "3×" instead of "over 6×") | Checked every number against the outputs and fixed them |

## How I tested it

`build_notebook.py` runs every cell from scratch (no errors, 21 charts). I compared each written finding with the printed results.

## Resources I used

- The Day 99 assignment PDF and starter notebook
- [nextspaceflight.com](https://nextspaceflight.com/) (source of the course data)
- [Launch Library 2 API by The Space Devs](https://thespacedevs.com/llapi)
- [Plotly choropleth maps](https://plotly.com/python/choropleth-maps/), [sunburst charts](https://plotly.com/python/sunburst-charts/) and [colour scales](https://plotly.com/python/builtin-colorscales/)
- [iso3166 on PyPI](https://pypi.org/project/iso3166/)
- [pandas `to_datetime`](https://pandas.pydata.org/docs/reference/api/pandas.to_datetime.html)
