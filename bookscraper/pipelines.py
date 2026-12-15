from datetime import datetime, timezone

import psycopg2
from itemadapter import ItemAdapter
from psycopg2.extras import execute_values
from scrapy.exceptions import DropItem


def _is_missing(value):
    """None and blank strings both count as 'no value'."""
    return value is None or (isinstance(value, str) and not value.strip())


def _matches_type(value, expected):
    """isinstance, with two fixes for Python quirks."""
    if isinstance(value, bool):
        # bool is a subclass of int, so True would otherwise pass as an int/float.
        return expected is bool
    if expected is float:
        # A whole-number price like 12 is fine as a float.
        return isinstance(value, (int, float))
    return isinstance(value, expected)


class ValidateBookPipeline:
    """Enforce the contract declared on the Item (see items.py).

    Spiders are responsible for delivering clean, typed values. This pipeline does
    not fix anything: it checks every field against its `required` and `type`
    metadata and drops items that break the contract. It never mentions a specific
    field, so adding a field to the Item needs no change here.
    """

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        errors = []

        for name in adapter.field_names():
            meta = adapter.get_field_meta(name)
            value = adapter.get(name)

            if _is_missing(value):
                if meta.get("required"):
                    errors.append(f"missing required field '{name}'")
                continue

            expected = meta.get("type")
            if expected and not _matches_type(value, expected):
                errors.append(
                    f"'{name}' should be {expected.__name__}, got {type(value).__name__}"
                )

        if errors:
            raise DropItem(f"{adapter.get('url')}: " + "; ".join(errors))

        # Contract met: tidy stray whitespace on text fields.
        for name in adapter.field_names():
            if isinstance(adapter.get(name), str):
                adapter[name] = adapter[name].strip()
        return item


class DuplicatesPipeline:
    """Drop books whose URL was already scraped in this run."""

    def __init__(self):
        self.seen = set()

    def process_item(self, item, spider):
        url = ItemAdapter(item)["url"]
        if url in self.seen:
            raise DropItem(f"Duplicate item: {url}")
        self.seen.add(url)
        return item


class PostgresPipeline:
    """Store books in PostgreSQL, updating rows that already exist.

    Upserting on the book URL (INSERT ... ON CONFLICT DO UPDATE) means re-running
    the spider refreshes prices and stock instead of creating duplicates, which is
    what a weekly job needs. Rows are written in batches.
    """

    DEFAULT_BATCH_SIZE = 100

    CREATE_TABLE = """
        CREATE TABLE IF NOT EXISTS books (
            id          SERIAL PRIMARY KEY,
            url         TEXT UNIQUE NOT NULL,
            title       TEXT NOT NULL,
            price       NUMERIC(8, 2),
            rating      INTEGER,
            in_stock    BOOLEAN,
            category    TEXT,
            description TEXT,
            scraped_at  TIMESTAMPTZ NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_books_category ON books (category);
    """

    UPSERT = """
        INSERT INTO books (url, title, price, rating, in_stock, category, description, scraped_at)
        VALUES %s
        ON CONFLICT (url) DO UPDATE SET
            title = EXCLUDED.title, price = EXCLUDED.price, rating = EXCLUDED.rating,
            in_stock = EXCLUDED.in_stock, category = EXCLUDED.category,
            description = EXCLUDED.description, scraped_at = EXCLUDED.scraped_at
    """

    def __init__(self, dsn, batch_size=DEFAULT_BATCH_SIZE):
        self.dsn = dsn
        self.batch_size = max(1, batch_size)
        self.buffer = []

    @classmethod
    def from_crawler(cls, crawler):
        settings = crawler.settings
        return cls(
            dsn=settings.get("POSTGRES_DSN"),
            batch_size=settings.getint("POSTGRES_BATCH_SIZE", cls.DEFAULT_BATCH_SIZE),
        )

    def open_spider(self, spider):
        self.conn = psycopg2.connect(self.dsn)
        with self.conn, self.conn.cursor() as cur:
            cur.execute(self.CREATE_TABLE)

    def process_item(self, item, spider):
        a = ItemAdapter(item)
        self.buffer.append(
            (
                a["url"], a.get("title"), a.get("price"), a.get("rating"),
                a.get("in_stock"), a.get("category"), a.get("description"),
                datetime.now(timezone.utc),
            )
        )
        if len(self.buffer) >= self.batch_size:
            self.flush()
        return item

    def flush(self):
        if not self.buffer:
            return
        with self.conn, self.conn.cursor() as cur:  # one transaction per batch
            execute_values(cur, self.UPSERT, self.buffer)
        self.buffer = []

    def close_spider(self, spider):
        self.flush()
        self.conn.close()
