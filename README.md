# Books Scrapy Project

A small, production-style Scrapy project for collecting book data from websites into one validated, typed schema and storing it in PostgreSQL. It is built so that each site gets its own spider while validation, de-duplication and storage are shared. One example spider (`books`) is included.

## What it demonstrates
- **Spider**: follows pagination and detail pages with XPath selectors, and turns the raw text into typed values (price to float, rating word to number, stock to boolean) using shared helpers.
- **Items**: `BookItem` is the contract every spider must meet. Each field declares its `type` and whether it is `required`.
- **Pipelines**: one validates items against that contract and drops bad ones, one drops duplicate URLs.
- **Settings**: `ROBOTSTXT_OBEY`, AutoThrottle, a concurrency limit, retries on transient HTTP errors and a custom User-Agent.
- **Database storage**: a `PostgresPipeline` upserts every book into PostgreSQL (`INSERT ... ON CONFLICT (url) DO UPDATE`), so re-running the spider refreshes prices and stock instead of duplicating rows. Writes are batched, one transaction per batch.
- **Feed export**: results are also written to `output/books.jsonl`.
- **Tests**: `pytest` covers the parsing helpers, validation, de-duplication, batching and upsert logic (database tests are skipped if PostgreSQL isn't available).

## Quick start (run it locally)
Needs Python 3 (developed and tested on 3.9) and a running PostgreSQL server.

```bash
# 1. Get the code and install dependencies
git clone https://github.com/angelouxx/scrapy_books.git
cd scrapy_books
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Create the databases (once). The spider creates the `books` table itself.
pg_isready                # should say "accepting connections"
createdb books            # where the data goes
createdb books_test       # used only by the tests

# 3. Run the tests (database tests are skipped if PostgreSQL isn't reachable)
pytest

# 4. Try a small crawl first, then the full one
scrapy list                                              # lists spiders (example: books)
scrapy crawl books -s CLOSESPIDER_ITEMCOUNT=20           # quick test, ~20 books
scrapy crawl books                                       # full crawl, about 3 minutes

# 5. Look at the results
psql books -c "SELECT COUNT(*) FROM books;"
head -n 2 output/books.jsonl
```

### Options
| What | Command |
|---|---|
| Use another database | `export DATABASE_URL="postgresql://user:password@host:5432/books"` |
| Change rows per database transaction (default 100) | `scrapy crawl books -s POSTGRES_BATCH_SIZE=500` |
| Stop after N items | `scrapy crawl books -s CLOSESPIDER_ITEMCOUNT=N` |
| Also write the feed to another file | `scrapy crawl books -O output/other.jsonl` (`output/books.jsonl` is still written; change the default in `FEEDS` in `settings.py`) |
| Quieter or noisier logs | `scrapy crawl books -s LOG_LEVEL=WARNING` (or `DEBUG`) |

Every crawl overwrites `output/books.jsonl` and upserts into PostgreSQL, so re-running refreshes existing rows instead of duplicating them. If PostgreSQL is not running, start it first (for example `brew services start postgresql` on macOS with Homebrew).

## Query the data
```bash
psql books -c "SELECT category, COUNT(*), ROUND(AVG(price), 2) AS avg_price FROM books GROUP BY category ORDER BY 2 DESC LIMIT 5;"
```

## Tests
The database tests use a separate `books_test` database and drop its `books` table on each run, so they never touch your real data. Set `TEST_DATABASE_URL` to point them somewhere else.
```bash
pytest                     # everything
pytest tests/test_helpers.py   # parsing helpers only, no database needed
```

## Output
Each line of `output/books.jsonl`:
```json
{"url": "...", "title": "...", "price": 51.77, "rating": 3, "in_stock": true, "category": "Poetry", "description": "..."}
```

## How the pieces fit
```
spider (finds + cleans)  ->  ValidateBookPipeline  ->  DuplicatesPipeline  ->  PostgresPipeline
  site-specific                 checks the contract       drops repeat URLs       upserts rows
```
- **Spiders do the site-specific work.** Every site formats prices, ratings and stock differently, so each spider finds the raw text and converts it with helpers from `bookscraper/helpers.py` (plus anything unique to the site, like this spider's `RATING_WORDS`).
- **`items.py` is the contract.** Every field declares its `type` and `required` flag.
- **Pipelines are generic.** `ValidateBookPipeline` loops over the Item's fields and drops anything that is missing a required value or has the wrong type. Its rules come entirely from the Item (it only reads `url` to label error messages), so adding a field only means editing `items.py`.

### Adding a new site
1. Write a spider that fills a `BookItem` with clean, typed values (reuse `parse_price` etc.).
2. Nothing else changes: the pipelines already enforce the contract.

If a site changes its HTML, the affected selector returns nothing, the field becomes `None`, and the validator drops the item with a message such as `missing required field 'price'`. Watch `item_dropped_count` in the crawl stats.

## Structure
| Path | Purpose |
|---|---|
| `bookscraper/spiders/books.py` | Crawl logic, selectors and site-specific cleaning |
| `bookscraper/items.py` | Item contract: field types and required flags |
| `bookscraper/helpers.py` | Parsing helpers shared by all spiders |
| `bookscraper/pipelines.py` | Validation, de-duplication and PostgreSQL storage |
| `tests/test_helpers.py` | Parsing helper tests |
| `tests/test_pipelines.py` | Pipeline unit tests |
| `tests/test_performance.py` | Shows validation cost is negligible next to network time |
| `bookscraper/settings.py` | Throttling, retries, feeds |
