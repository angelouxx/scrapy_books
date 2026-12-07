import re

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class CleanBookPipeline:
    """Convert raw strings into proper types."""

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        match = re.search(r"[\d.]+", adapter.get("price") or "")
        adapter["price"] = float(match.group()) if match else None

        adapter["rating"] = RATING_MAP.get(adapter.get("rating"))
        adapter["in_stock"] = "in stock" in (adapter.get("in_stock") or "").lower()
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
