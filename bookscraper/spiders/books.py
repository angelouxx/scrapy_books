import scrapy

from bookscraper.items import BookItem


class BooksSpider(scrapy.Spider):
    """Crawl every category and page of books.toscrape.com and scrape each book."""

    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/"]

    def parse(self, response):
        # Follow each book on the listing page
        for href in response.css("article.product_pod h3 a::attr(href)").getall():
            yield response.follow(href, callback=self.parse_book)

        # Follow pagination
        next_page = response.css("li.next a::attr(href)").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response):
        item = BookItem()
        item["url"] = response.url
        item["title"] = response.css("div.product_main h1::text").get()
        item["price"] = response.css("p.price_color::text").get()
        item["rating"] = response.css("p.star-rating::attr(class)").re_first(r"star-rating (\w+)")
        item["in_stock"] = " ".join(response.css("p.availability::text").getall()).strip()
        item["category"] = response.css("ul.breadcrumb li:nth-child(3) a::text").get()
        item["description"] = response.css("#product_description + p::text").get()
        yield item
