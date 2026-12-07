# Books Scrapy Project

A small, production-style Scrapy project that crawls [books.toscrape.com](https://books.toscrape.com), a sandbox site built for practicing web scraping.

## What it demonstrates
- **Spider**: follows pagination and book detail pages with CSS selectors.
- **Items**: a typed `BookItem` schema.
- **Pipelines**: one cleans data (price to float, rating word to number, stock to boolean), one drops duplicate URLs.
- **Settings**: `ROBOTSTXT_OBEY`, AutoThrottle, a concurrency limit, retries on transient HTTP errors and a custom User-Agent.
- **Feed export**: results are written to `output/books.jsonl`.

## Setup
```bash
git clone https://github.com/angelouxx/scrapy_books.git
cd scrapy_books
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
scrapy crawl books
```
For a quick test, stop after a few items:
```bash
scrapy crawl books -s CLOSESPIDER_ITEMCOUNT=20
```

## Output
Each line of `output/books.jsonl`:
```json
{"url": "...", "title": "...", "price": 51.77, "rating": 3, "in_stock": true, "category": "Poetry", "description": "..."}
```

## Structure
| Path | Purpose |
|---|---|
| `bookscraper/spiders/books.py` | Crawl logic and selectors |
| `bookscraper/items.py` | Item schema |
| `bookscraper/pipelines.py` | Cleaning and de-duplication |
| `bookscraper/settings.py` | Throttling, retries, feeds |
