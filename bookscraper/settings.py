import os

BOT_NAME = "bookscraper"
SPIDER_MODULES = ["bookscraper.spiders"]
NEWSPIDER_MODULE = "bookscraper.spiders"

ROBOTSTXT_OBEY = True
USER_AGENT = "bookscraper-portfolio-demo (+https://github.com/angelouxx)"

# Be polite: throttle automatically based on server latency
CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 4
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 0.5
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0

# Retry transient failures
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [429, 500, 502, 503, 504, 522, 524]

# Cache responses locally while developing selectors
HTTPCACHE_ENABLED = False

ITEM_PIPELINES = {
    "bookscraper.pipelines.ValidateBookPipeline": 100,
    "bookscraper.pipelines.DuplicatesPipeline": 200,
    "bookscraper.pipelines.PostgresPipeline": 300,
}

# Connection string for PostgreSQL. Override with the DATABASE_URL environment variable.
POSTGRES_DSN = os.environ.get("DATABASE_URL", "postgresql://localhost/books")

# Rows written per database transaction. Override per run: -s POSTGRES_BATCH_SIZE=500
POSTGRES_BATCH_SIZE = 100

FEEDS = {
    "output/books.jsonl": {"format": "jsonlines", "encoding": "utf8", "overwrite": True},
}

LOG_LEVEL = "INFO"
FEED_EXPORT_ENCODING = "utf-8"
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
