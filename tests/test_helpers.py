import pytest

from bookscraper.helpers import parse_in_stock, parse_price


@pytest.mark.parametrize(
    "text, expected",
    [
        ("£51.77", 51.77),
        ("$1,299.00", 1299.0),
        ("51,77 €", 51.77),
        ("1.299,00 €", 1299.0),
        ("1,299", 1299.0),
        ("12", 12.0),
        (".", None),
        ("free", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("In stock (22 available)", True),
        ("IN STOCK", True),
        ("Out of stock", False),
        ("", False),
        (None, False),
    ],
)
def test_parse_in_stock(text, expected):
    assert parse_in_stock(text) is expected
