"""Why making ValidateBookPipeline "100x faster" is not possible, and not worth it.

Two independent arguments, each checked by a test:

1. FLOOR. The pipeline must check 7 fields (required + type). Even a hand-unrolled
   function that does exactly that, with no loop, no metadata lookup and no error
   collection, cannot be anywhere near 100x faster. The gap is the price of being
   generic (reading the schema from items.py), and it is small in absolute terms.

2. AMDAHL. Total crawl time is dominated by network requests (~1.5 s per page when
   measured; the test assumes a very generous 50 ms). Even an infinitely fast
   validator would shave well under 1% off the crawl.

Timings use the minimum of several repeats, which is the standard way to filter out
noise from other processes. Thresholds are deliberately loose so the test does not
flake on slow machines: they assert orders of magnitude, not exact numbers.
"""

import timeit

from bookscraper.items import BookItem
from bookscraper.pipelines import ValidateBookPipeline

N = 20_000
REPEATS = 5


def make_item():
    return BookItem(
        url="https://books.toscrape.com/catalogue/a_1/index.html",
        title="A Book",
        price=51.77,
        rating=3,
        in_stock=True,
        category="Poetry",
        description="Text " * 50,
    )


def unrolled_check(item):
    """The fastest straightforward pure-Python check of the same 7 fields."""
    get = item.get
    url, title, price = get("url"), get("title"), get("price")
    rating, in_stock = get("rating"), get("in_stock")
    category, description = get("category"), get("description")
    if type(url) is not str or not url.strip():
        raise ValueError("url")
    if type(title) is not str or not title.strip():
        raise ValueError("title")
    if type(price) not in (float, int):
        raise ValueError("price")
    if rating is not None and type(rating) is not int:
        raise ValueError("rating")
    if in_stock is not None and type(in_stock) is not bool:
        raise ValueError("in_stock")
    if category is not None and type(category) is not str:
        raise ValueError("category")
    if description is not None and type(description) is not str:
        raise ValueError("description")
    return item


def best_seconds_per_call(fn, item):
    runs = timeit.repeat(lambda: fn(item), number=N, repeat=REPEATS)
    return min(runs) / N


def test_unrolled_floor_is_not_100x_faster():
    """Even the best hand-written equivalent is nowhere near 100x faster."""
    item = make_item()
    pipeline = ValidateBookPipeline()

    generic = best_seconds_per_call(lambda i: pipeline.process_item(i, None), item)
    floor = best_seconds_per_call(unrolled_check, item)

    speedup = generic / floor
    print(f"\ngeneric: {generic * 1e6:.2f} us   unrolled floor: {floor * 1e6:.2f} us   "
          f"max possible speedup: {speedup:.1f}x")
    assert speedup < 100


def test_validation_is_negligible_next_to_one_request():
    """Amdahl's law: speeding up a tiny slice of the work can't speed up the whole."""
    item = make_item()
    pipeline = ValidateBookPipeline()
    generic = best_seconds_per_call(lambda i: pipeline.process_item(i, None), item)

    request_floor = 0.050  # assume a 50 ms page fetch; measured was ~1500 ms
    share = generic / request_floor
    print(f"\nvalidation = {share:.4%} of one (optimistically fast) request")
    assert share < 0.01  # under 1%, so even infinite speedup gains <1%
