import os
from decimal import Decimal
from types import SimpleNamespace

import psycopg2
import pytest
from scrapy.exceptions import DropItem
from scrapy.settings import Settings

from bookscraper.items import BookItem
from bookscraper.pipelines import (
    DuplicatesPipeline,
    PostgresPipeline,
    ValidateBookPipeline,
)


def clean_item(**overrides):
    """An item as a spider should deliver it: already cleaned and typed."""
    item = BookItem(
        url="https://books.toscrape.com/catalogue/a_1/index.html",
        title="A Book",
        price=51.77,
        rating=3,
        in_stock=True,
        category="Poetry",
        description="Text",
    )
    item.update(overrides)
    return item


def test_validate_accepts_clean_item():
    out = ValidateBookPipeline().process_item(clean_item(), spider=None)
    assert out["price"] == 51.77


def test_validate_allows_missing_optional_fields():
    out = ValidateBookPipeline().process_item(clean_item(rating=None, description=None), spider=None)
    assert out["rating"] is None


@pytest.mark.parametrize("field", ["url", "title", "price"])
def test_validate_drops_when_required_field_missing(field):
    with pytest.raises(DropItem, match=field):
        ValidateBookPipeline().process_item(clean_item(**{field: None}), spider=None)


def test_validate_drops_blank_required_string():
    with pytest.raises(DropItem, match="title"):
        ValidateBookPipeline().process_item(clean_item(title="   "), spider=None)


def test_validate_drops_wrong_type():
    # a spider forgot to clean the price: still the raw string
    with pytest.raises(DropItem, match="price"):
        ValidateBookPipeline().process_item(clean_item(price="£51.77"), spider=None)


def test_validate_rejects_bool_as_number():
    with pytest.raises(DropItem, match="rating"):
        ValidateBookPipeline().process_item(clean_item(rating=True), spider=None)


def test_validate_reports_all_errors_at_once():
    with pytest.raises(DropItem) as err:
        ValidateBookPipeline().process_item(clean_item(title=None, price="x"), spider=None)
    assert "title" in str(err.value) and "price" in str(err.value)


def test_validate_strips_whitespace():
    out = ValidateBookPipeline().process_item(clean_item(title="  A Book \n"), spider=None)
    assert out["title"] == "A Book"


def test_duplicates_pipeline_drops_second_item():
    p = DuplicatesPipeline()
    p.process_item(clean_item(), spider=None)
    with pytest.raises(DropItem):
        p.process_item(clean_item(), spider=None)


@pytest.fixture
def pg_dsn():
    """A throwaway test database. Skips the test if PostgreSQL is not reachable."""
    dsn = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost/books_test")
    try:
        conn = psycopg2.connect(dsn)
    except psycopg2.OperationalError:
        pytest.skip("PostgreSQL test database not available (createdb books_test)")
    with conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS books")
    conn.close()
    return dsn


def run_pipeline(dsn, items):
    p = PostgresPipeline(dsn)
    p.open_spider(spider=None)
    for item in items:
        p.process_item(item, None)
    p.close_spider(spider=None)


def fetch(dsn, sql):
    with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def test_batch_size_comes_from_settings():
    crawler = SimpleNamespace(settings=Settings({"POSTGRES_DSN": "x", "POSTGRES_BATCH_SIZE": "7"}))
    assert PostgresPipeline.from_crawler(crawler).batch_size == 7  # "7" as passed by -s


def test_batch_size_defaults_when_not_set():
    crawler = SimpleNamespace(settings=Settings({"POSTGRES_DSN": "x"}))
    assert PostgresPipeline.from_crawler(crawler).batch_size == 100


def test_flushes_every_batch_size_items():
    p = PostgresPipeline("unused-dsn", batch_size=3)
    flushed = []

    def fake_flush():  # no database needed to test when flushing is triggered
        flushed.append(len(p.buffer))
        p.buffer = []

    p.flush = fake_flush
    for i in range(7):
        p.process_item(clean_item(url=f"https://example.com/{i}"), None)
    assert flushed == [3, 3]  # 7th item is still buffered until close_spider


def test_postgres_pipeline_inserts_rows(pg_dsn):
    run_pipeline(pg_dsn, [clean_item(), clean_item(url="https://books.toscrape.com/b_2/index.html")])
    assert fetch(pg_dsn, "SELECT count(*) FROM books") == [(2,)]


def test_postgres_pipeline_upserts_on_rerun(pg_dsn):
    run_pipeline(pg_dsn, [clean_item()])
    # second run, same URL, new price: must update, not insert
    run_pipeline(pg_dsn, [clean_item(price=10.0)])
    rows = fetch(pg_dsn, "SELECT price, in_stock FROM books")
    assert rows == [(Decimal("10.00"), True)]


def test_postgres_pipeline_flushes_in_batches(pg_dsn):
    items = [clean_item(url=f"https://books.toscrape.com/b_{i}/index.html") for i in range(250)]
    run_pipeline(pg_dsn, items)
    assert fetch(pg_dsn, "SELECT count(*) FROM books") == [(250,)]
