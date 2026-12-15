"""Parsing helpers shared by every spider.

Each function takes messy text from a web page and returns a clean Python value,
or None when the text can't be understood. They never raise on bad input: one odd
page should produce an empty field (which the validation pipeline then judges),
not crash the crawl.
"""

import re


def parse_price(text):
    """Turn a price string into a float.

    Handles the common formats:
        "£51.77"      -> 51.77
        "$1,299.00"   -> 1299.0
        "51,77 €"     -> 51.77
        "1.299,00 €"  -> 1299.0
    """
    if not text:
        return None

    # Keep only digits and the two separator characters.
    number = re.sub(r"[^\d.,]", "", text)
    if not re.search(r"\d", number):
        return None

    last_dot, last_comma = number.rfind("."), number.rfind(",")
    if last_dot != -1 and last_comma != -1:
        # Both present: whichever comes last is the decimal point.
        decimal = "." if last_dot > last_comma else ","
    elif last_dot != -1 or last_comma != -1:
        # Only one kind present. A single separator followed by 1-2 digits is a
        # decimal point ("51,77"); anything else is a thousands separator ("1,299").
        sep = "." if last_dot != -1 else ","
        digits_after = len(number) - number.rfind(sep) - 1
        decimal = sep if digits_after in (1, 2) and number.count(sep) == 1 else None
    else:
        decimal = None

    if decimal:
        whole, _, fraction = number.rpartition(decimal)
        number = re.sub(r"[.,]", "", whole) + "." + fraction
    else:
        number = re.sub(r"[.,]", "", number)

    try:
        return float(number)
    except ValueError:
        return None


def parse_in_stock(text):
    """True if the availability text says the item is in stock, else False."""
    return "in stock" in (text or "").lower()
