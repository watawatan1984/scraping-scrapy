from __future__ import annotations

from collections.abc import AsyncIterator, Iterable
from typing import Any

from scrapy import Request
from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from scraper.extraction import extract_value
from scraper.loaders import load_product_item
from scraper.models import ScrapyConfig


class DemoCrawlSpider(CrawlSpider):
    name = "demo_crawl"
    rules = (
        Rule(
            LinkExtractor(allow=r"/catalog/page-\d+\.html"), callback="parse_listing", follow=True
        ),
        Rule(
            LinkExtractor(allow=r"/catalog/detail-\d+\.html"), callback="parse_detail", follow=False
        ),
    )

    def __init__(self, config: ScrapyConfig | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.config = config
        if config:
            self.start_urls = config.start_urls
            self.required_fields = [field.name for field in config.extract.fields if field.required]
            self.dedupe_keys = config.output.dedupe_keys
        else:
            self.required_fields = []
            self.dedupe_keys = []
        self.pages_seen = 0
        self._items_seen = 0

    def start_requests(self) -> Iterable[Request]:
        if not self.config:
            for url in self.start_urls:
                yield Request(url, callback=self._parse)
            return
        for url in self.config.start_urls:
            yield Request(url, callback=self.parse_listing)

    async def start(self) -> AsyncIterator[Request]:
        for request in self.start_requests():
            yield request

    def _requests_to_follow(self, response: Response) -> Iterable[Request]:
        if self.config:
            return ()
        return (request for request in super()._requests_to_follow(response) if request is not None)

    def parse_listing(self, response: Response) -> Iterable[dict[str, str] | Request]:
        if not self.config:
            return
        if self.pages_seen >= self.config.limits.max_pages:
            return
        self.pages_seen += 1
        for row in response.css(self.config.extract.row_selector):
            if self._items_seen >= self.config.limits.max_items:
                return
            item = load_product_item(
                {
                    field.name: extract_value(row, field, base_url=response.url)
                    for field in self.config.extract.fields
                }
            )
            self._items_seen += 1
            yield item

        next_css = self.config.crawler.pagination.next_css
        if (
            next_css
            and self.pages_seen < self.config.limits.max_pages
            and self._items_seen < self.config.limits.max_items
        ):
            next_href = response.css(next_css).get()
            if next_href:
                yield response.follow(next_href, callback=self.parse_listing)

    def parse_detail(self, response: Response) -> dict[str, str]:
        return {
            "title": response.css("h1::text").get(default="").strip(),
            "price": response.css(".price::text").get(default="").strip(),
        }
