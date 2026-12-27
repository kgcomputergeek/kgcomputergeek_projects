"""
Day 93: Custom Web Scraper
--------------------------
A Scrapy spider that collects all 1,000 books from Books to Scrape
(https://books.toscrape.com), a practice bookstore made for learning web
scraping, and saves them to books.csv.

How to run:
    pip install -r requirements.txt
    python3 books_spider.py          # crawl -> books.csv (takes about a minute)
    python3 analyze_books.py         # books.csv -> book_report.md

Or with Scrapy's own command:
    scrapy runspider books_spider.py -O books.csv

Sources I used:
https://docs.scrapy.org/en/latest/intro/tutorial.html
https://books.toscrape.com
"""

import re

import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.exceptions import DropItem

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
CSV_FILE = "books.csv"
FIELDS = ["title", "category", "price_gbp", "rating", "in_stock", "upc",
          "description", "url", "image_url"]

# The site writes star ratings as a CSS class: <p class="star-rating Three">
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


# ----------------------------------------------------------- cleaning helpers --
# Plain functions, so they can be tested without crawling anything.

def parse_price(text):
    """'£51.77' -> 51.77"""
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(match.group()) if match else None


def parse_rating(css_class):
    """'star-rating Three' -> 3"""
    for word in (css_class or "").split():
        if word in RATING_WORDS:
            return RATING_WORDS[word]
    return None


def parse_stock(text):
    """'In stock (22 available)' -> 22, 'Out of stock' -> 0"""
    match = re.search(r"(\d+)\s+available", text or "")
    return int(match.group(1)) if match else 0


def clean_description(text):
    """The site shows a cut-off preview, then the full description, then '...more'.
    Keep just the full description."""
    text = re.sub(r"\s*\.\.\.more\s*$", "", (text or "").strip())
    start = text[:40]
    repeat = text.find(start, 1) if len(start) == 40 else -1
    return text[repeat:] if repeat > 0 else text


# ------------------------------------------------------------------ the spider --

class BooksSpider(scrapy.Spider):
    name = "books"
    start_urls = [START_URL]

    custom_settings = {
        # Be polite, even to a practice site: a few requests at a time, with a pause
        "CONCURRENT_REQUESTS_PER_DOMAIN": 4,
        "DOWNLOAD_DELAY": 0.1,
        "AUTOTHROTTLE_ENABLED": True,
        "ROBOTSTXT_OBEY": True,
        "USER_AGENT": "Day93-BooksScraper (100 Days of Python learning project)",
        # Save pages on disk so re-running while testing doesn't hit the site again
        "HTTPCACHE_ENABLED": True,
        "HTTPCACHE_EXPIRATION_SECS": 24 * 60 * 60,
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        """A catalogue page: follow every book on it, then the "next" button."""
        for link in response.css("article.product_pod h3 a::attr(href)").getall():
            yield response.follow(link, callback=self.parse_book)

        next_page = response.css("li.next a::attr(href)").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response):
        """One book's page: pull out every field we want."""
        main = response.css("div.product_main")
        table = {row.css("th::text").get(): row.css("td::text").get()
                 for row in response.css("table.table-striped tr")}
        yield {
            "title": main.css("h1::text").get(),
            # Breadcrumb: Home > Books > Poetry > A Light in the Attic
            "category": response.css("ul.breadcrumb li:nth-child(3) a::text").get(),
            "price_gbp": parse_price(main.css("p.price_color::text").get()),
            "rating": parse_rating(main.css("p.star-rating::attr(class)").get()),
            "in_stock": parse_stock(table.get("Availability")),
            "upc": table.get("UPC"),
            "description": clean_description(
                response.css("#product_description + p::text").get()),
            "url": response.url,
            "image_url": response.urljoin(response.css("#product_gallery img::attr(src)").get("")),
        }


class CleanBookPipeline:
    """Every scraped book passes through here before it's written to the CSV."""

    def open_spider(self, spider):
        self.seen_upcs = set()

    def process_item(self, item, spider):
        if not item.get("title") or item.get("price_gbp") is None:
            raise DropItem(f"Missing title or price: {item.get('url')}")
        if item["upc"] in self.seen_upcs:
            raise DropItem(f"Duplicate book: {item['title']}")
        self.seen_upcs.add(item["upc"])
        item["title"] = item["title"].strip()
        item["category"] = (item.get("category") or "Unknown").strip()
        return item


# Scrapy lets you pass the pipeline class itself (works with both ways of running)
BooksSpider.custom_settings["ITEM_PIPELINES"] = {CleanBookPipeline: 100}


def sort_csv(path=CSV_FILE):
    """Scrapy saves books in whatever order the pages arrive. Sort them so the
    CSV is the same every run (by category, then title)."""
    import pandas as pd

    books = pd.read_csv(path)
    books.sort_values(["category", "title"], key=lambda col: col.str.lower()).to_csv(path, index=False)
    return len(books)


if __name__ == "__main__":
    process = CrawlerProcess(settings={
        "FEEDS": {CSV_FILE: {"format": "csv", "fields": FIELDS, "overwrite": True,
                             "encoding": "utf-8"}},
    })
    process.crawl(BooksSpider)
    process.start()                 # blocks until the crawl is finished
    print(f"\nSaved {sort_csv()} books to {CSV_FILE}")
