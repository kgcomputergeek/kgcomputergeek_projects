# Day 93 — Custom Web Scraper 📚🕷️

As an avid reader, I scraped a bookstore. A **Scrapy** spider crawls all 50 pages of
[Books to Scrape](https://books.toscrape.com), visits every one of the **1,000 books**, and saves
them to [`books.csv`](books.csv). Then a pandas script turns the CSV into a report:
[`book_report.md`](book_report.md).

Books to Scrape is a practice bookstore built for learning web scraping (Scrapy's own tutorial
uses its sister site), so it's fine to crawl. Its prices and ratings are made up.

## What's in the CSV

| Column | Example | How it's scraped |
|---|---|---|
| `title` | A Light in the Attic | `div.product_main h1` |
| `category` | Poetry | 3rd link in the breadcrumb (Home › Books › **Poetry**) |
| `price_gbp` | 51.77 | `£51.77` → number |
| `rating` | 3 | The CSS class `star-rating Three` → 3 |
| `in_stock` | 22 | `In stock (22 available)` → 22 |
| `upc` | a897fe39b1053632 | Product information table |
| `description` | It's hard to imagine a world without… | The paragraph after `#product_description` |
| `url`, `image_url` | https://books.toscrape.com/… | Page address and cover image |

## Highlights from the report

- **1,000 books** in **50 categories**, £10.00 to £59.99 (average £35.07)
- **8,585 copies** in stock, worth **£300,188.27**
- Cheapest 5-star book: *An Abundance of Katherines*, £10.00
- Highest-rated category: **Poetry** (3.53 stars on average)
- Price vs. rating correlation: **0.03**, so pricier books don't rate higher (the site assigned them randomly)

```
★★★★★  ███████████████████████████████████████        196
★★★★☆  ████████████████████████████████████           179
★★★☆☆  █████████████████████████████████████████      203
★★☆☆☆  ███████████████████████████████████████        196
★☆☆☆☆  █████████████████████████████████████████████  226
```

## How the spider works

1. Start at catalogue page 1
2. For each of the 20 books on the page, **follow the link** to the book's own page (`parse_book`)
3. Click **"next"** and repeat until page 50
4. Every book passes through `CleanBookPipeline`, which drops duplicates and books missing a title or price
5. Scrapy writes the CSV; then it's sorted by category and title so it's identical every run

The first run took about 2½ minutes for 1,051 pages.

## Run it

```bash
cd day93_files
pip install -r requirements.txt
python3 books_spider.py      # crawl -> books.csv
python3 analyze_books.py     # books.csv -> book_report.md
```

Or with Scrapy's own command: `scrapy runspider books_spider.py -O books.csv`

## Being polite

Even on a practice site, the spider follows good scraping manners:

- Only **4 requests at a time**, with a short delay, plus Scrapy's **AutoThrottle**, which slows down if the site gets slow
- **Obeys `robots.txt`**
- Identifies itself honestly as a learning project (User-Agent)
- **Caches pages** for 24 hours, so re-running while testing doesn't hit the site again (a cached re-run takes 1.5 seconds)

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **Descriptions came out doubled** and ended in `...more` | The site's description is a cut-off preview, then the full text, then "...more" | `clean_description()` removes "...more" and keeps only the full copy (it finds where the opening words appear a second time) |
| **Ratings aren't text on the page** | Stars are drawn with CSS: `<p class="star-rating Three">` | Read the class and turn the word into a number (`"Three"` → 3) |
| **The listing pages don't have stock counts** or categories | Those are only on each book's own page | Follow every book link (1,000 extra pages) instead of only reading the 50 listing pages |
| **Scrapy saves books in a random order** | It downloads several pages at once, and they finish in whatever order the site answers | Sort by category, then title, after the crawl. A re-run now gives a byte-for-byte identical CSV |
| **Each test run would re-download 1,051 pages** | Every run starts from scratch | Turned on Scrapy's HTTP cache (`.scrapy/` folder, not committed): re-runs take 1.5 seconds and don't touch the site |
| **Weird categories: "Default" and "Add a comment"** | Those are real category names on the site (placeholder data) | Kept them, since the scraper should report what the site says |
| **2 books have no description** (e.g. *Alice in Wonderland*) | Those pages don't have one | Left blank in the CSV instead of skipping the book |

## Resources I used

- Assignment PDF: suggested topics (I picked books, like the Audible idea, but on a site made for scraping)
- [Scrapy tutorial](https://docs.scrapy.org/en/latest/intro/tutorial.html) (spiders, `response.follow`, CSS selectors, feed exports)
- [Books to Scrape](https://books.toscrape.com) (the practice site)
- The course's earlier web scraping lessons (Beautiful Soup and Selenium)
