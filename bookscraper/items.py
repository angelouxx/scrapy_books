import scrapy


class BookItem(scrapy.Item):
    """The contract every spider must follow.

    Each Field carries two pieces of metadata that the validation pipeline reads:
      type     -- the Python type the value must have (after the spider has cleaned it)
      required -- True if the item must be dropped when the value is missing/None
    """

    url = scrapy.Field(type=str, required=True)
    title = scrapy.Field(type=str, required=True)
    price = scrapy.Field(type=float, required=True)
    rating = scrapy.Field(type=int, required=False)
    in_stock = scrapy.Field(type=bool, required=False)
    category = scrapy.Field(type=str, required=False)
    description = scrapy.Field(type=str, required=False)
