import scrapy

from bookscraper.helpers import parse_in_stock, parse_price
from bookscraper.items import BookItem


class BooksSpider(scrapy.Spider):
    """Crawl every category and page of books.toscrape.com and scrape each book."""

    name = "books"

    # Site-specific: this site writes ratings as words in a CSS class. Another site
    # would have its own mapping (or none), which is why it lives in the spider.
    RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/"]

    def parse(self, response):
        # Follow each book on the listing page
        for href in response.xpath("//article[contains(@class, 'product_pod')]//h3/a/@href").getall():
            yield response.follow(href, callback=self.parse_book)

        # Follow pagination
        next_page = response.xpath("//li[@class='next']/a/@href").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response):
        rating_word = response.xpath("//p[contains(@class, 'star-rating')]/@class").re_first(r"star-rating (\w+)")
        availability = " ".join(response.xpath("//p[contains(@class, 'availability')]/text()").getall())

        item = BookItem()
        item["url"] = response.url
        item["title"] = response.xpath("//div[contains(@class, 'product_main')]/h1/text()").get()
        item["price"] = parse_price(response.xpath("//p[contains(@class, 'price_color')]/text()").get())
        item["rating"] = self.RATING_WORDS.get(rating_word)
        item["in_stock"] = parse_in_stock(availability)
        item["category"] = response.xpath("//ul[@class='breadcrumb']/li[3]/a/text()").get()
        item["description"] = response.xpath(
            "//div[@id='product_description']/following-sibling::*[1][self::p]/text()"
        ).get()
        yield item
