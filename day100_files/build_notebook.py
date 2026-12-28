"""
Builds and runs Fatal_Force_Analysis.ipynb (Day 100), saving every output so the
charts show on GitHub. Plotly charts are interactive in Colab and saved as PNG
images elsewhere (GitHub can't show interactive Plotly charts).

    python build_notebook.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
OUT = HERE / "Fatal_Force_Analysis.ipynb"
REPO_RAW = "https://raw.githubusercontent.com/kgcomputergeek/kgcomputergeek_projects/master/day100_files"
COLAB = "https://colab.research.google.com/github/kgcomputergeek/kgcomputergeek_projects/blob/master/day100_files/Fatal_Force_Analysis.ipynb"

cells = []


def md(text):
    cells.append(nbformat.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbformat.v4.new_code_cell(text.strip()))


md(f"""
# Day 100 — Fatal Force: Deaths Involving Police in the United States

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB})

Since January 1, 2015, [The Washington Post](https://www.washingtonpost.com/graphics/investigations/police-shootings-database/)
has recorded every fatal shooting in the US by a police officer in the line of duty.
This notebook looks at the course's copy of that data (**2,535 deaths, January 2015 to July 2017**)
together with 2015 US Census data for each city: poverty rate, high school graduation rate,
median household income, and racial makeup.

**A note before starting:** every row in this data is a person who died. I removed the names right after
loading, so no one is identified in this notebook, and I've tried to describe what the data shows carefully,
including where it falls short.
""")

md("### Setup")
code(f"""
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import matplotlib.pyplot as plt
import seaborn as sns

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    pio.renderers.default = "colab"
else:            # saved as images so the charts show on GitHub
    pio.renderers.default = "png"
    pio.renderers["png"].width, pio.renderers["png"].height = 1000, 560
pio.templates.default = "plotly_white"
pd.options.display.float_format = "{{:,.2f}}".format
sns.set_theme(style="whitegrid")

DATA_URL = "{REPO_RAW}"

def load_csv(name):
    try:
        return pd.read_csv(name, encoding="windows-1252")
    except FileNotFoundError:          # in Colab: read it from GitHub
        return pd.read_csv(f"{{DATA_URL}}/{{name}}", encoding="windows-1252")
""")

md("### Load the Data")
code("""
df_hh_income = load_csv("Median_Household_Income_2015.csv")
df_pct_poverty = load_csv("Pct_People_Below_Poverty_Level.csv")
df_pct_completed_hs = load_csv("Pct_Over_25_Completed_High_School.csv")
df_share_race_city = load_csv("Share_of_Race_By_City.csv")
df_fatalities = load_csv("Deaths_by_Police_US.csv")

# The names of the people who died aren't needed for any of the analysis, so my copy of the data
# leaves them out. (This line also removes them if you load the course's original file.)
df_fatalities = df_fatalities.drop(columns=["name"], errors="ignore")
""")

md("""
# Preliminary Data Exploration
Shape, columns, missing values and duplicates for each table.
""")
code("""
tables = {"Household income": df_hh_income, "Poverty": df_pct_poverty, "High school": df_pct_completed_hs,
          "Race by city": df_share_race_city, "Fatalities": df_fatalities}
for name, table in tables.items():
    missing = table.isna().sum()
    print(f"{name}: {table.shape[0]:,} rows x {table.shape[1]} columns | duplicates: {table.duplicated().sum()}")
    print(f"   columns: {table.columns.tolist()}")
    print(f"   missing: {missing[missing > 0].to_dict() or 'none'}")
""")

md("""
## Data Cleaning

- **Census tables:** some cities have `-` or `(X)` instead of a number (no data). I turn them into `NaN`
  so they're **left out of averages**. Replacing them with 0 would wrongly say "0% poverty".
- **Fatalities:** `race` is missing for 195 people, `age` for 77, `armed` for 9 and `flee` for 65.
  I label those as **unknown** instead of guessing.
- **Dates** are day/month/year (`02/01/15` = January 2, 2015).
""")
code("""
df_pct_poverty["poverty_rate"] = pd.to_numeric(df_pct_poverty["poverty_rate"], errors="coerce")
df_pct_completed_hs["percent_completed_hs"] = pd.to_numeric(df_pct_completed_hs["percent_completed_hs"], errors="coerce")
df_hh_income["Median Income"] = pd.to_numeric(df_hh_income["Median Income"], errors="coerce")
race_cols = ["share_white", "share_black", "share_native_american", "share_asian", "share_hispanic"]
df_share_race_city[race_cols] = df_share_race_city[race_cols].apply(pd.to_numeric, errors="coerce")

RACES = {"W": "White", "B": "Black", "H": "Hispanic", "A": "Asian", "N": "Native American", "O": "Other"}
df_fatalities["race"] = df_fatalities["race"].map(RACES).fillna("Unknown")
df_fatalities["armed"] = df_fatalities["armed"].fillna("unknown")
df_fatalities["flee"] = df_fatalities["flee"].fillna("Unknown")
df_fatalities["gender"] = df_fatalities["gender"].map({"M": "Men", "F": "Women"})
df_fatalities["date"] = pd.to_datetime(df_fatalities["date"], format="%d/%m/%y")
print(f"Deaths from {df_fatalities['date'].min():%B %d, %Y} to {df_fatalities['date'].max():%B %d, %Y}")
df_fatalities.head()
""")

md("""
# Chart the Poverty Rate in each US State
Each state's number is the **average of its cities' poverty rates** (the data is by city, not by person,
so a small town counts as much as a big city).
""")
code("""
poverty = df_pct_poverty.groupby("Geographic Area")["poverty_rate"].mean().sort_values(ascending=False)
fig = px.bar(poverty, color=poverty.values, color_continuous_scale="Reds",
             title="Average poverty rate by state (%)", labels={"value": "Poverty rate (%)", "Geographic Area": "State"})
fig.update_layout(coloraxis_showscale=False, showlegend=False)
fig.show()
print(f"Highest: {poverty.index[0]} ({poverty.iloc[0]:.1f}%)   Lowest: {poverty.index[-1]} ({poverty.iloc[-1]:.1f}%)")
""")
md("**Mississippi has the highest average poverty rate (26.9%)**, then Arizona and Georgia. **New Jersey has the lowest (8.2%).**")

md("# Chart the High School Graduation Rate by US State")
code("""
grad = df_pct_completed_hs.groupby("Geographic Area")["percent_completed_hs"].mean().sort_values()
fig = px.bar(grad, color=grad.values, color_continuous_scale="Blues", range_y=[70, 95],
             title="Adults 25+ who finished high school, by state (%)",
             labels={"value": "Finished high school (%)", "Geographic Area": "State"})
fig.update_layout(coloraxis_showscale=False, showlegend=False)
fig.show()
print(f"Lowest: {grad.index[0]} ({grad.iloc[0]:.1f}%)   Highest: {grad.index[-1]} ({grad.iloc[-1]:.1f}%)")
""")
md("**Texas has the lowest rate (75.7%)**, then Mississippi and Georgia. **Massachusetts has the highest (92.4%).** (The axis starts at 70% so the differences are visible.)")

md("""
# Poverty Rates vs High School Graduation Rates
### A line chart with two y-axes
""")
code("""
both = pd.concat([poverty, grad], axis=1).sort_values("poverty_rate")
fig = go.Figure()
fig.add_trace(go.Scatter(x=both.index, y=both["poverty_rate"], name="Poverty rate (%)", line_color="#c1121f"))
fig.add_trace(go.Scatter(x=both.index, y=both["percent_completed_hs"], name="Finished high school (%)",
                         line_color="#1d4e89", yaxis="y2"))
fig.update_layout(title="States sorted by poverty rate: graduation goes down as poverty goes up",
                  yaxis=dict(title="Poverty rate (%)"),
                  yaxis2=dict(title="Finished high school (%)", overlaying="y", side="right"))
fig.show()
""")
md("### Seaborn jointplot (scatter + KDE)")
code("""
g = sns.jointplot(data=both, x="poverty_rate", y="percent_completed_hs", kind="scatter", color="#5f4bb6", height=6)
g.plot_joint(sns.kdeplot, color="#e4572e", levels=5)
g.set_axis_labels("Poverty rate (%)", "Finished high school (%)")
plt.show()
""")
md("### Seaborn regression line")
code("""
sns.lmplot(data=both, x="poverty_rate", y="percent_completed_hs", height=5, aspect=1.4,
           scatter_kws={"color": "#5f4bb6"}, line_kws={"color": "#e4572e"})
plt.xlabel("Poverty rate (%)"); plt.ylabel("Finished high school (%)")
plt.show()
print(f"Correlation: {both.corr().iloc[0, 1]:.2f}")
""")
md("""
**They move strongly in opposite directions (correlation −0.86):** states with more poverty have fewer adults
who finished high school. This shows they're linked, not that one causes the other.
""")

md("""
# Racial Makeup of Each US State
Again an average of each state's cities, so it isn't exactly the state's population.
""")
code("""
makeup = df_share_race_city.groupby("Geographic area")[race_cols].mean()
makeup.columns = ["White", "Black", "Native American", "Asian", "Hispanic"]
makeup = makeup.sort_values("White")
fig = px.bar(makeup, title="Average racial makeup of cities, by state (%)", height=650,
             labels={"value": "% of population", "Geographic area": "State", "variable": ""},
             color_discrete_sequence=["#9aa5b1", "#1d4e89", "#2a9d8f", "#e9c46a", "#e4572e"])
fig.show()
""")

md("# People Killed by Race (Donut Chart)")
code("""
by_race = df_fatalities["race"].value_counts()
fig = px.pie(names=by_race.index, values=by_race.values, hole=0.5, title="People killed by police, by race (2015–Jul 2017)",
             color_discrete_sequence=px.colors.qualitative.Safe)
fig.update_traces(textinfo="label+percent")
fig.show()
""")

md("# Men vs Women")
code("""
genders = df_fatalities["gender"].value_counts()
fig = px.bar(genders, color=genders.index, title="People killed by police: men and women",
             color_discrete_map={"Men": "#1d4e89", "Women": "#e4572e"}, labels={"value": "Deaths", "gender": ""})
fig.update_layout(showlegend=False)
fig.show()
print(f"Men: {genders['Men']:,} ({genders['Men'] / genders.sum():.0%}).  Women: {genders['Women']:,}.  "
      f"About {genders['Men'] / genders['Women']:.0f} men for every woman.")
""")

md("# Age and Manner of Death, by Gender (Box Plot)")
code("""
fig = px.box(df_fatalities.dropna(subset=["age"]), x="manner_of_death", y="age", color="gender",
             title="Age by manner of death, split by gender",
             labels={"manner_of_death": "", "age": "Age", "gender": ""},
             color_discrete_map={"Men": "#1d4e89", "Women": "#e4572e"})
fig.show()
print(df_fatalities.groupby(["manner_of_death", "gender"])["age"].median().unstack().round(0))
""")
md("""
Almost everyone was **shot** (93%); the rest were **shot and Tasered**. The ages look very similar for men and women
and for both manners of death, with middle values in the 30s.
""")

md("""
# Were People Armed?
`armed` describes what the person had, as reported. "Undetermined" and "unknown" mean it wasn't clear.
""")
code("""
armed = df_fatalities["armed"].value_counts()
top = armed.head(10)
fig = px.bar(top[::-1], orientation="h", title="What people had with them (top 10)", color_discrete_sequence=["#5f4bb6"],
             labels={"value": "Deaths", "armed": ""})
fig.update_layout(showlegend=False)
fig.show()
unclear = df_fatalities["armed"].isin(["undetermined", "unknown"])
print(f"Had a weapon or object: {(~df_fatalities['armed'].isin(['unarmed']) & ~unclear).mean():.1%}")
print(f"Gun: {(df_fatalities['armed'] == 'gun').mean():.1%}   Unarmed: {(df_fatalities['armed'] == 'unarmed').mean():.1%}"
      f"   Not clear: {unclear.mean():.1%}")
""")
md("""
**About 88% had some kind of weapon or object**, most often a **gun (55%)**, then a knife and a vehicle.
**171 people (6.7%) were unarmed**, and in about 5% it wasn't clear. "Toy weapon" (104) is its own category.
""")

md("# How Old Were the People Killed?")
code("""
ages = df_fatalities["age"].dropna()
print(f"Under 25: {(ages < 25).mean():.1%} of people with a known age.   Median age: {ages.median():.0f}")
fig, ax = plt.subplots(figsize=(10, 5))
sns.histplot(ages, bins=40, kde=True, color="#5f4bb6", ax=ax)
ax.set(title="Ages of people killed by police", xlabel="Age", ylabel="People")
plt.show()
""")
md("### Age distribution for each race")
code("""
fig, ax = plt.subplots(figsize=(10, 5))
known = df_fatalities[df_fatalities["race"] != "Unknown"].dropna(subset=["age"])
for race in ["White", "Black", "Hispanic", "Asian", "Native American"]:
    sns.kdeplot(known.loc[known["race"] == race, "age"], label=race, ax=ax, linewidth=2)
ax.set(title="Age distribution by race", xlabel="Age", ylabel="Density")
ax.legend()
plt.show()
known.groupby("race")["age"].median().sort_values().rename("median age")
""")
md("""
**About 18% were under 25**, and the median age was 34. The age curves differ by race:
**Black, Hispanic and Native American people killed were younger** (median ages 29–31) than White people (38).
""")

md("# Race of People Killed")
code("""
fig = px.bar(by_race, color=by_race.index, title="People killed by police, by race",
             color_discrete_sequence=px.colors.qualitative.Safe, labels={"value": "Deaths", "race": ""})
fig.update_layout(showlegend=False)
fig.show()
known_race = by_race.drop("Unknown")
(known_race / known_race.sum() * 100).round(1).rename("% of people with known race")
""")
md("""
Counting people whose race is known: **51% were White, 26% Black and 18% Hispanic.**
Raw counts don't tell the whole story, though. The US population in 2016 was about **61% White (non-Hispanic),
13% Black and 18% Hispanic** ([US Census QuickFacts](https://www.census.gov/quickfacts/fact/table/US/PST045216)),
so **Black Americans were killed at about twice their share of the population**,
while White Americans were below theirs. The next sections look at this by city.
""")

md("# Mental Illness and Police Killings")
code("""
mental = df_fatalities["signs_of_mental_illness"].mean()
fig = px.pie(names=["Signs of mental illness", "No signs reported"], values=[mental, 1 - mental], hole=0.5,
             title="Did the person show signs of mental illness?", color_discrete_sequence=["#e4572e", "#9aa5b1"])
fig.show()
print(f"{mental:.1%} showed signs of mental illness")
""")
md("**1 in 4 people killed (25%) showed signs of mental illness**, according to the Post's records.")

md("# Which Cities Have the Most Police Killings?")
code("""
top_cities = df_fatalities["city"].value_counts().head(10)
fig = px.bar(top_cities[::-1], orientation="h", title="Top 10 cities by number of police killings (2015–Jul 2017)",
             color_discrete_sequence=["#c1121f"], labels={"value": "Deaths", "city": ""})
fig.update_layout(showlegend=False)
fig.show()
""")
md("""
**Los Angeles (39), Phoenix (31) and Houston (27)** have the most. These are also some of the biggest cities,
so this is a count, not a rate per person. The data doesn't have city populations, so I can't call any city "the most dangerous".
""")

md("""
# Rate of Death by Race in the Top 10 Cities
For each of the top 10 cities: what share of the people killed were Black, White or Hispanic, compared with
that group's share of the city's population. A number above 1 means the group was killed more than its share of the city.
""")
code("""
top_state = (df_fatalities[df_fatalities["city"].isin(top_cities.index)]
             .groupby("city")["state"].agg(lambda s: s.mode()[0]))
rows = []
for city, state in top_state.items():
    census = df_share_race_city[(df_share_race_city["Geographic area"] == state)
                                & (df_share_race_city["City"].str.startswith(city + " city"))]
    if census.empty:
        continue
    people = df_fatalities[(df_fatalities["city"] == city) & (df_fatalities["race"] != "Unknown")]
    for race, col in [("Black", "share_black"), ("White", "share_white"), ("Hispanic", "share_hispanic")]:
        killed = (people["race"] == race).mean() * 100
        population = census[col].iloc[0]
        rows.append({"City": city, "Race": race, "% of people killed": killed,
                     "% of city population": population, "Ratio": killed / population if population else np.nan})
rate = pd.DataFrame(rows)
fig = px.bar(rate, x="City", y="Ratio", color="Race", barmode="group",
             title="Share of people killed ÷ share of city population (1 = matches the population)",
             color_discrete_map={"Black": "#1d4e89", "White": "#9aa5b1", "Hispanic": "#e4572e"})
fig.add_hline(y=1, line_dash="dash", line_color="#333333")
fig.show()
rate.pivot(index="City", columns="Race", values="Ratio").round(1)
""")
md("""
In **all 10 cities, Black residents were killed at a higher share than their share of the population**:
from 1.1× in Phoenix up to 2.9× in Los Angeles, and over 2× in 7 of the 10. White residents were below 1 in 9 of the 10 cities
(Austin was the exception at 1.1).
With 15–39 deaths per city, these ratios can swing a lot from a few cases, and the census shares here
count Hispanic people of any race (so the groups overlap), so treat them as a rough comparison.
""")

md("# Choropleth Map of Police Killings by US State")
code("""
by_state = df_fatalities["state"].value_counts().rename_axis("State").reset_index(name="Deaths")
fig = px.choropleth(by_state, locations="State", locationmode="USA-states", color="Deaths", scope="usa",
                    color_continuous_scale="Reds", title="Police killings by state (2015–Jul 2017)")
fig.show()
by_state.head(5)
""")
md("""
**California (424), Texas (225) and Florida (154)** have the most, which are also the three most populated states.
They're **not** the states with the highest poverty rates (Mississippi, Arizona, Georgia), so the raw count follows
population more than poverty. Arizona is the exception: high poverty and the 4th most killings (118).
""")

md("# Number of Police Killings Over Time")
code("""
monthly = df_fatalities.set_index("date").resample("MS").size().rename("Deaths").to_frame()
monthly["6-month average"] = monthly["Deaths"].rolling(6).mean()
fig = px.line(monthly, title="Police killings per month, with a 6-month rolling average",
              color_discrete_sequence=["#c9c9d6", "#c1121f"], labels={"value": "Deaths", "date": ""})
fig.show()
print(df_fatalities["date"].dt.year.value_counts().sort_index().rename("deaths per year (2017 = Jan–Jul)"))
""")
md("""
**There's no clear trend up or down: about 80 a month (roughly 2–3 every day).**
2015 had 991 and 2016 had 963. 2017 only goes to July (581), which is on the same pace.
""")

md("""
# Epilogue
The Washington Post's own analysis is [here](https://www.washingtonpost.com/graphics/investigations/police-shootings-database/).

### What I learned
- **Missing data needs a decision.** `-` and `(X)` in the census tables mean "no data", so I left them out of averages
  instead of using 0, which would have made places look poorer or richer than they are.
- **Counts vs rates.** Big states and cities have more deaths partly because more people live there.
  Comparing with population (like the race ratios) tells a different story than the raw numbers.
- **Averages of cities aren't averages of people.** The state numbers here treat a town of 500 like a city of a million.
- **Being careful with a sensitive topic:** removing names, saying "unknown" instead of guessing,
  and pointing out what the data can't show.
""")

nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["colab"] = {"provenance": []}
print("Running the notebook...")
NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbformat.write(nb, OUT)
print(f"Saved {OUT.name}")
