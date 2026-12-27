"""
Day 93: analyze the scraped books
---------------------------------
Reads books.csv (made by books_spider.py) and writes book_report.md:
a summary of the bookstore, best bargains, and the biggest categories.

    python3 analyze_books.py
"""

import pandas as pd

CSV_FILE = "books.csv"
REPORT_FILE = "book_report.md"
BAR = "█"


def stars(rating):
    return "★" * rating + "☆" * (5 - rating)


def table(frame):
    """A DataFrame as a Markdown table (without needing the 'tabulate' package)."""
    header = "| " + " | ".join(frame.columns) + " |"
    rule = "|" + "---|" * len(frame.columns)
    rows = ["| " + " | ".join(str(value) for value in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, rule, *rows])


def build_report(books):
    lines = ["# Books to Scrape: what I found", ""]

    # --- overview
    lines += [
        "## Overview", "",
        f"- **{len(books):,} books** in **{books.category.nunique()} categories**",
        f"- Prices from **£{books.price_gbp.min():.2f}** to **£{books.price_gbp.max():.2f}** "
        f"(average £{books.price_gbp.mean():.2f})",
        f"- **{books.in_stock.sum():,} copies** in stock, worth "
        f"**£{(books.price_gbp * books.in_stock).sum():,.2f}** altogether",
        f"- Average rating: **{books.rating.mean():.2f} / 5**", "",
    ]

    # --- ratings
    counts = books.rating.value_counts().sort_index(ascending=False)
    lines += ["## Ratings", "", "```"]
    for rating, count in counts.items():
        lines.append(f"{stars(rating)}  {BAR * round(count / 5):<46} {count}")
    lines += ["```", ""]

    # --- bargains
    bargains = (books[books.rating == 5].nsmallest(10, "price_gbp")
                [["title", "category", "price_gbp"]]
                .assign(price_gbp=lambda f: f.price_gbp.map("£{:.2f}".format))
                .rename(columns={"title": "Title", "category": "Category", "price_gbp": "Price"}))
    lines += ["## Best bargains: cheapest 5-star books", "", table(bargains), ""]

    # --- categories
    by_category = (books.groupby("category")
                   .agg(books=("title", "count"), avg_price=("price_gbp", "mean"), avg_rating=("rating", "mean"))
                   .sort_values("books", ascending=False))
    top = (by_category.head(10).reset_index()
           .assign(avg_price=lambda f: f.avg_price.map("£{:.2f}".format),
                   avg_rating=lambda f: f.avg_rating.map("{:.2f}".format))
           .rename(columns={"category": "Category", "books": "Books",
                            "avg_price": "Avg price", "avg_rating": "Avg rating"}))
    lines += ["## Biggest categories", "", table(top), ""]

    bigger = by_category[by_category.books >= 10]
    best = bigger.avg_rating.idxmax()
    lines += [f"Highest-rated category (10+ books): **{best}** "
              f"({bigger.avg_rating.max():.2f} stars on average).", ""]

    # --- price vs rating
    correlation = books.price_gbp.corr(books.rating)
    lines += [
        "## Do better books cost more?", "",
        f"The correlation between price and rating is **{correlation:.2f}**: basically none "
        "(1 would mean pricier books always rate higher). That makes sense here, because "
        "this is a practice site where prices and ratings were assigned randomly.", "",
    ]

    # --- almost gone
    last_copies = books[books.in_stock == 1].sort_values("title")
    lines += ["## Last copies", "",
              f"**{len(last_copies)} books** have only 1 copy left, for example: "
              + ", ".join(f"*{t}*" for t in last_copies.title.head(5)) + ".", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    books = pd.read_csv(CSV_FILE)
    report = build_report(books)
    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        file.write(report)
    print(report)
    print(f"\nSaved {REPORT_FILE}")
