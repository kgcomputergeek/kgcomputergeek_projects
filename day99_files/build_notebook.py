"""
Builds and runs Space_Race_Analysis.ipynb (Day 99), saving every output so the
charts show on GitHub. Charts are Plotly: interactive in Colab, saved as PNG images
here (GitHub can't show interactive Plotly charts).

    python build_notebook.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
OUT = HERE / "Space_Race_Analysis.ipynb"
REPO_RAW = "https://raw.githubusercontent.com/kgcomputergeek/kgcomputergeek_projects/master/day99_files"
COLAB = "https://colab.research.google.com/github/kgcomputergeek/kgcomputergeek_projects/blob/master/day99_files/Space_Race_Analysis.ipynb"

cells = []


def md(text):
    cells.append(nbformat.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbformat.v4.new_code_cell(text.strip()))


md(f"""
# Day 99 — Analyse and Visualise the Space Race 🚀

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB})

Every space mission launch from **Sputnik in 1957 to August 2020** (4,324 launches), scraped from
[nextspaceflight.com](https://nextspaceflight.com/launches/) by the course.
Plus a bonus: launch counts **up to today (2021–2026)** from the free
[Launch Library 2 API](https://thespacedevs.com/llapi), because Next Spaceflight doesn't offer a public API yet.

**Questions I answer:**
- Who launched the most missions, and who led each year?
- How much do launches cost, and has that changed?
- Which months are most popular for launches?
- Have space missions gotten safer?
- The Cold War: USA vs USSR
""")

md("### Setup")
code("""
%pip install --quiet --disable-pip-version-check iso3166
""")
code(f"""
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.io as pio
import matplotlib.pyplot as plt
import seaborn as sns
from iso3166 import countries

# Charts are interactive in Colab. Anywhere else they're saved as images,
# so they still show up when the notebook is viewed on GitHub.
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    pio.renderers.default = "colab"
else:
    pio.renderers.default = "png"
    pio.renderers["png"].width, pio.renderers["png"].height = 1000, 560
pio.templates.default = "plotly_white"
pd.options.display.float_format = "{{:,.2f}}".format

DATA_URL = "{REPO_RAW}"
""")

md("### Load the data\nIt loads the CSV from this folder, or from GitHub when running in Colab.")
code("""
def load_csv(name):
    try:
        return pd.read_csv(name)
    except FileNotFoundError:
        return pd.read_csv(f"{DATA_URL}/{name}")

df_data = load_csv("mission_launches.csv")
df_data.head()
""")

md("""
# Preliminary Data Exploration
Shape, column names, missing values and duplicates.
""")
code("""
print("Rows, columns:", df_data.shape)
print("Columns:", df_data.columns.tolist())
print("\\nMissing values:\\n", df_data.isna().sum())
print("\\nDuplicate rows:", df_data.duplicated().sum())
print("Duplicates once the two index columns are ignored:",
      df_data.drop(columns=["Unnamed: 0", "Unnamed: 0.1"]).duplicated().sum())
""")

md("""
## Data Cleaning

- `Unnamed: 0` and `Unnamed: 0.1` are just old row numbers, so I drop them.
- Once they're gone, **1 row is an exact duplicate**, so I drop it too.
- `Price` is text (some values have commas, like `"5,000.0"`), so I turn it into numbers. It's in **USD millions**.
  Most launches (about 78%) have no price, so price charts only use launches that have one.
- `Date` comes in two formats (with and without a time), so I parse it with `format="mixed"`.
- I pull out the **rocket** from `Detail` (the part before `|`) and the **country** from the end of `Location`.
""")
code("""
df = df_data.drop(columns=["Unnamed: 0", "Unnamed: 0.1"]).drop_duplicates().copy()
df["Price"] = pd.to_numeric(df["Price"].astype(str).str.replace(",", ""), errors="coerce")
df["Date"] = pd.to_datetime(df["Date"], format="mixed", utc=True)
df["Year"] = df["Date"].dt.year
df["Month"] = df["Date"].dt.month
df["Rocket"] = df["Detail"].str.split("|").str[0].str.strip()
df["Success"] = df["Mission_Status"] == "Success"
print(f"{len(df):,} launches from {df['Date'].min():%b %d, %Y} to {df['Date'].max():%b %d, %Y}")
print(f"Launches with a price: {df['Price'].notna().sum():,} of {len(df):,}")
""")

md("""
### Countries
The last part of `Location` is usually the country, but not always. These are the fixes the course suggests,
because the launch site isn't a country (or the country is part of a bigger one):

| In the data | Country |
|---|---|
| New Mexico, Pacific Missile Range Facility, Gran Canaria | USA (US launches; Gran Canaria = a US Pegasus rocket dropped from a plane) |
| Barents Sea, Russia | Russian Federation |
| Yellow Sea | China |
| Shahrud Missile Test Site | Iran |

**Pacific Ocean** launches (Sea Launch, a multinational company) don't belong to one country, so they're left off the maps.
""")
code("""
FIXES = {
    "New Mexico": "USA", "Pacific Missile Range Facility": "USA", "Gran Canaria": "USA",
    "Barents Sea": "Russian Federation", "Russia": "Russian Federation",
    "Yellow Sea": "China", "Shahrud Missile Test Site": "Iran, Islamic Republic of",
    "Iran": "Iran, Islamic Republic of", "North Korea": "Korea, Democratic People's Republic of",
    "South Korea": "Korea, Republic of",
}
df["Country"] = df["Location"].str.split(", ").str[-1].replace(FIXES)

def iso3(name):
    try:
        return countries.get(name).alpha3
    except KeyError:
        return None   # Pacific Ocean (Sea Launch)

df["ISO"] = df["Country"].map(iso3)
df[["Location", "Country", "ISO"]].drop_duplicates("Country").sort_values("Country")
""")

md("## Descriptive Statistics")
code("""
df.describe(include="all").T[["count", "unique", "top", "freq", "mean", "min", "max"]]
""")

md("# Number of Launches per Company")
code("""
by_org = df["Organisation"].value_counts()
print(f"{len(by_org)} organisations. Top 5:\\n{by_org.head().to_string()}")
fig = px.bar(by_org.head(20)[::-1], orientation="h", color=by_org.head(20)[::-1].values,
             color_continuous_scale="Agsunset", title="Top 20 organisations by number of launches (1957–2020)",
             labels={"value": "Launches", "Organisation": ""})
fig.update_layout(coloraxis_showscale=False, showlegend=False, height=650)
fig.show()
""")
md("""
**The Soviet Union's RVSN USSR launched the most (1,777)**, more than 6 times the next one (Arianespace, 279).
After that come General Dynamics (251), CASC from China (250) and NASA (203).
""")

md("# Number of Active versus Retired Rockets")
code("""
rockets = df.drop_duplicates("Rocket")["Rocket_Status"].value_counts()
print("Unique rockets:", rockets.to_dict())
print("Launches:", df["Rocket_Status"].value_counts().to_dict())
fig = px.pie(names=["Retired", "Active"], values=[rockets["StatusRetired"], rockets["StatusActive"]],
             hole=0.5, title="Rocket models: retired vs still active",
             color_discrete_sequence=["#5b6b7a", "#e4572e"])
fig.update_traces(textinfo="label+value+percent")
fig.show()
""")

md("# Distribution of Mission Status")
code("""
status = df["Mission_Status"].value_counts()
print((status / len(df) * 100).round(1).astype(str).add("%").to_string())
fig = px.bar(status, color=status.index, title="How did the missions go?",
             labels={"value": "Launches", "Mission_Status": ""},
             color_discrete_map={"Success": "#2a9d8f", "Failure": "#e63946",
                                 "Partial Failure": "#f4a261", "Prelaunch Failure": "#6c757d"})
fig.update_layout(showlegend=False)
fig.show()
""")
md("**About 9 in 10 launches (89.7%) succeeded.** Failures, partial failures and prelaunch failures make up the rest.")

md("""
# How Expensive are the Launches?
`Price` is in USD millions. Only about 1 in 5 launches has a price.
""")
code("""
prices = df["Price"].dropna()
print(prices.describe().round(1).to_string())
fig = px.histogram(prices, nbins=40, log_y=True, title="Launch prices (USD millions, log scale)",
                   labels={"value": "Price (USD millions)"}, color_discrete_sequence=["#5f4bb6"])
fig.update_layout(showlegend=False, yaxis_title="Launches (log scale)")
fig.show()
""")
md("""
Most launches cost **under $100 million** (the median is about $62M), but a few are huge:
the **$5 billion** Energia launches, NASA's Saturn V at about **$1.16 billion** and the Space Shuttle at **$450 million**.
I used a log scale so the small bars don't disappear next to the big ones.
""")

md("# Choropleth Map: Number of Launches by Country")
code("""
by_country = df.dropna(subset=["ISO"]).groupby(["ISO", "Country"]).size().reset_index(name="Launches")
fig = px.choropleth(by_country, locations="ISO", color="Launches", hover_name="Country",
                    color_continuous_scale="matter", title="Launches by country (1957–2020)")
fig.show()
by_country.sort_values("Launches", ascending=False).head(8)
""")
md("""
**Russia** leads, closely followed by the **USA**. Kazakhstan is high because the Soviet Union (and later Russia)
launched from the Baikonur Cosmodrome there. France's launches are mostly from French Guiana.
""")

md("# Choropleth Map: Number of Failures by Country")
code("""
fails = df[~df["Success"]].dropna(subset=["ISO"]).groupby(["ISO", "Country"]).size().reset_index(name="Failures")
fig = px.choropleth(fails, locations="ISO", color="Failures", hover_name="Country",
                    color_continuous_scale="matter", title="Failed launches by country (anything not a full success)")
fig.show()
fails.sort_values("Failures", ascending=False).head(6)
""")

md("# Sunburst Chart: Countries, Organisations, and Mission Status")
code("""
sun = df.groupby(["Country", "Organisation", "Mission_Status"]).size().reset_index(name="Launches")
fig = px.sunburst(sun, path=["Country", "Organisation", "Mission_Status"], values="Launches",
                  title="Country → organisation → mission status", height=750)
fig.show()
""")

md("""
# Total Money Spent by Organisation
Only launches with a price count, so this is a **lower bound**: for example, the Soviet program has very few prices.
""")
code("""
spent = df.groupby("Organisation")["Price"].sum().sort_values(ascending=False)
spent = spent[spent > 0]
fig = px.bar(spent.head(15)[::-1] / 1000, orientation="h", title="Total spent on launches (USD billions, priced launches only)",
             labels={"value": "USD billions", "Organisation": ""}, color_discrete_sequence=["#5f4bb6"])
fig.update_layout(showlegend=False)
fig.show()
(spent.head(10) / 1000).round(1).rename("USD billions")
""")
md("**NASA spent the most, about $76 billion**, mostly on Space Shuttle launches. Arianespace, ULA and RVSN USSR come next.")

md("# Money Spent per Launch by Organisation")
code("""
per_launch = df.groupby("Organisation")["Price"].mean().dropna().sort_values(ascending=False)
fig = px.bar(per_launch[::-1], orientation="h", title="Average price per launch (USD millions)",
             labels={"value": "USD millions", "Organisation": ""}, color_discrete_sequence=["#e4572e"], height=650)
fig.update_layout(showlegend=False)
fig.show()
per_launch.head(5).round(1)
""")
md("""
**RVSN USSR's average ($5,000M)** comes from just two priced Energia launches, the most expensive rocket in the data.
NASA is next (about $512M on average, from the Saturn V and Space Shuttle). Newer companies like SpaceX (about $55M) and Rocket Lab ($7.5M) are much cheaper per launch.
""")

md("# Number of Launches per Year")
code("""
per_year = df.groupby("Year").size()
fig = px.bar(per_year, title="Launches per year (1957–Aug 2020)", labels={"value": "Launches"},
             color_discrete_sequence=["#5f4bb6"])
fig.update_layout(showlegend=False)
fig.show()
print(f"Busiest year: {per_year.idxmax()} with {per_year.max()} launches")
""")

md("# Launches Month-on-Month, with a Rolling Average")
code("""
monthly = df.set_index("Date").resample("MS").size().rename("Launches").to_frame()
monthly["12-month average"] = monthly["Launches"].rolling(12).mean()
fig = px.line(monthly, title="Launches per month, with a 12-month rolling average",
              color_discrete_sequence=["#c9c9d6", "#e4572e"], labels={"value": "Launches", "Date": ""})
fig.show()
top = monthly["Launches"].idxmax()
print(f"Busiest month ever: {top:%B %Y} with {monthly['Launches'].max()} launches")
""")

md("# Which Months are Most and Least Popular for Launches?")
code("""
import calendar
by_month = df.groupby("Month").size()
by_month.index = [calendar.month_abbr[m] for m in by_month.index]
fig = px.bar(by_month, title="All launches by calendar month", labels={"value": "Launches", "index": ""},
             color=by_month.values, color_continuous_scale="Agsunset")
fig.update_layout(coloraxis_showscale=False, showlegend=False)
fig.show()
print(f"Most popular: {by_month.idxmax()} ({by_month.max()}). Least popular: {by_month.idxmin()} ({by_month.min()})")
""")
md("""
**December is the most popular month (450 launches) and January the least (268).** The data can't say why.
My guess is a push to launch before the end of the year and a slow start after the holidays, more than weather,
since launch sites are in both hemispheres.
""")

md("# How has the Launch Price Changed Over Time?")
code("""
price_year = df.dropna(subset=["Price"]).groupby("Year")["Price"].agg(["mean", "count"]).reset_index()
fig = px.line(price_year, x="Year", y="mean", markers=True, log_y=True, hover_data=["count"],
              title="Average launch price per year (USD millions, log scale, priced launches only)",
              labels={"mean": "Average price (USD millions)"}, color_discrete_sequence=["#e4572e"])
fig.show()
""")
md("""
The most expensive years were **1970–72** (NASA's Saturn V Moon rockets, about $1.16 billion each) and
**1987–88** (the two $5 billion Energia launches). Since then the average has kept dropping:
about $150M in the 2000s, $98M in the 2010s and $57M in 2020, as cheaper rockets like Falcon 9 and Long March took over.
""")

md("# Launches over Time by the Top 10 Organisations")
code("""
top10 = df["Organisation"].value_counts().head(10).index
org_year = df[df["Organisation"].isin(top10)].groupby(["Year", "Organisation"]).size().reset_index(name="Launches")
fig = px.line(org_year, x="Year", y="Launches", color="Organisation",
              title="Launches per year by the top 10 organisations", height=600)
fig.show()
""")
md("""
**RVSN USSR dominated the 1960s–80s.** After the Soviet Union ended in 1991 its launches stopped, and the field
spread out. Since 2016 **CASC (China)** has launched the most of these ten. (SpaceX isn't in the all-time top 10,
but it was the busiest organisation in 2017; see the last chart.)
""")

md("""
# Cold War Space Race: USA vs USSR
The Cold War lasted until 1991. The **USSR** here includes launches from **Russia and Kazakhstan**
(the Soviet Union launched from Baikonur, in what is now Kazakhstan).
""")
code("""
cold = df[df["Year"] <= 1991].copy()
cold["Superpower"] = np.select([cold["ISO"] == "USA", cold["ISO"].isin(["RUS", "KAZ"])], ["USA", "USSR"], None)
cold = cold.dropna(subset=["Superpower"])
totals = cold["Superpower"].value_counts()
fig = px.pie(names=totals.index, values=totals.values, hole=0.4, title="Total launches, 1957–1991",
             color=totals.index, color_discrete_map={"USA": "#1d4e89", "USSR": "#c1121f"})
fig.update_traces(textinfo="label+value+percent")
fig.show()
""")
md("**The USSR launched over twice as many missions as the USA** during the Cold War (1,770 vs 662).")

md("## Launches Year-on-Year by the Two Superpowers")
code("""
yearly = cold.groupby(["Year", "Superpower"]).size().reset_index(name="Launches")
fig = px.bar(yearly, x="Year", y="Launches", color="Superpower", barmode="group",
             title="USA vs USSR launches per year", color_discrete_map={"USA": "#1d4e89", "USSR": "#c1121f"})
fig.show()
""")
md("The USA launched more only in **1958–1962**. From 1963 on, the USSR launched more every year, often 4 or 5 times as many.")

md("## Mission Failures Year-on-Year")
code("""
fail_year = cold[~cold["Success"]].groupby(["Year", "Superpower"]).size().reset_index(name="Failures")
fig = px.bar(fail_year, x="Year", y="Failures", color="Superpower", barmode="group",
             title="Failed launches per year (Cold War)", color_discrete_map={"USA": "#1d4e89", "USSR": "#c1121f"})
fig.show()
""")

md("## Percentage of Failures over Time")
code("""
fail_pct = (1 - df.groupby("Year")["Success"].mean()) * 100
fig = px.line(fail_pct, markers=True, title="Share of launches that weren't a full success, per year (all countries)",
              labels={"value": "% not successful", "Year": ""}, color_discrete_sequence=["#e63946"])
fig.update_layout(showlegend=False)
fig.show()
print(f"1957–1966: {fail_pct.loc[1957:1966].mean():.0f}% on average.  2011–2020: {fail_pct.loc[2011:2020].mean():.0f}%")
""")
md("""
**Space missions have gotten much safer.** In the first ten years about a third of launches failed;
in the last ten years it's about 1 in 14 (7%). There are still bad years when new rockets are being tested.
""")

md("""
# Which Country Led Each Year?
For every year, the country with the most launches (and then counting only successful launches).
""")
code("""
def leader_by_year(data):
    counts = data.groupby(["Year", "Country"]).size().reset_index(name="Launches")
    return counts.loc[counts.groupby("Year")["Launches"].idxmax()]

leaders = leader_by_year(df)
leaders_ok = leader_by_year(df[df["Success"]])
fig = px.bar(leaders, x="Year", y="Launches", color="Country",
             title="The country with the most launches each year")
fig.show()
changed = leaders.merge(leaders_ok, on="Year", suffixes=("", "_success"))
changed = changed[changed["Country"] != changed["Country_success"]]
print("Years where the leader changes if you only count successful launches:")
changed[["Year", "Country", "Launches", "Country_success", "Launches_success"]]
""")
md("""
- **1957–1968:** the USA and the Soviet Union swap the lead (Soviet launches from Baikonur show as **Kazakhstan**).
- **1969–1991:** the Soviet Union (Russia) leads every year.
- **1992–2017:** the USA leads. Careful: after 1991, Russia's launches from Baikonur count as Kazakhstan,
  so Russia's total is split in two here.
- **2018–2020:** **China** leads.

Only counting successful launches changes the leader in just 4 years (1967, 1968, 1993 and 2020).
""")

md("# Which Organisation Launched the Most Each Year?")
code("""
org_lead = df.groupby(["Year", "Organisation"]).size().reset_index(name="Launches")
org_lead = org_lead.loc[org_lead.groupby("Year")["Launches"].idxmax()]
fig = px.bar(org_lead, x="Year", y="Launches", color="Organisation",
             title="The organisation with the most launches each year", height=600)
fig.show()
org_lead[org_lead["Year"] >= 2015]
""")
md("""
**RVSN USSR** led through the **1970s and 1980s**. **CASC (China)** led in **2018, 2019 and 2020**
(2020 is only up to August).
""")

md("""
# Bonus: Launches up to Today (2021–2026)
The course dataset stops in August 2020. I wanted to see what happened next, but Next Spaceflight
doesn't have a public API yet. So these counts come from the free
[Launch Library 2 API](https://thespacedevs.com/llapi) by The Space Devs, saved to
`launches_2021_2026.csv` on Dec 27, 2026 (so 2026 isn't quite complete).
The two sources count launches a little differently, so compare the trend, not exact numbers.
2020 is left out because the course data stops in August that year.
""")
code("""
recent = load_csv("launches_2021_2026.csv")
recent["Source"] = "Launch Library 2"
older = per_year.loc[2000:2019].rename("Launches").reset_index()
older["Source"] = "Course data (nextspaceflight.com)"
both = pd.concat([older, recent])
fig = px.bar(both, x="Year", y="Launches", color="Source", title="Launches per year, 2000–2026",
             color_discrete_map={"Course data (nextspaceflight.com)": "#5f4bb6", "Launch Library 2": "#e4572e"})
fig.show()
recent
""")
code("""
# To refresh the bonus numbers yourself (6 calls; the free API allows about 15 per hour):
REFRESH = False
if REFRESH:
    import requests
    rows = []
    for year in range(2021, 2027):
        r = requests.get("https://ll.thespacedevs.com/2.3.0/launches/previous/",
                         params={"net__gte": f"{year}-01-01", "net__lt": f"{year + 1}-01-01", "limit": 1, "mode": "list"},
                         timeout=30)
        rows.append({"Year": year, "Launches": r.json()["count"]})
    print(pd.DataFrame(rows))
""")
md("""
**Launches more than doubled after 2020**: about 160 in 2021 to over 300 a year in 2025 and 2026,
mostly thanks to SpaceX's reusable Falcon 9 and its Starlink satellites. In 2019 there were about 110.

# What I learned
- Real data needs cleaning first: junk columns, a duplicate, prices as text with commas, two date formats,
  and locations that aren't countries. Otherwise it's garbage in, garbage out.
- Missing data changes the story: only 1 in 5 launches has a price, so "money spent" is a lower bound.
- A few huge values (the $5 billion Energia) can hide everything else, so log scales helped.
- Space got a lot safer: from about 1 in 3 launches failing in the first decade to about 1 in 14 in the 2010s.
- How you group the data matters: splitting Soviet/Russian launches between Russia and Kazakhstan demonstrated changes in who "leads".
""")

nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["colab"] = {"provenance": []}
print("Running the notebook...")
NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbformat.write(nb, OUT)
print(f"Saved {OUT.name}")
