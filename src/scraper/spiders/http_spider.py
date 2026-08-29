from __future__ import annotations

from collections.abc import Iterable

import scrapy
from scrapy.http import Response

from scraper.extraction import extract_value, normalize_row
from scraper.models import ScrapyConfig


class DemoHttpSpider(scrapy.Spider):
    name = "demo_http"
    start_urls = ["http://127.0.0.1:8767/catalog/page-1.html"]

    def __init__(self, config: ScrapyConfig | None = None, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.config = config
        self.pages_seen = 0
        if config:
            self.start_urls = config.start_urls
            self.required_fields = [field.name for field in config.extract.fields if field.required]
        else:
            self.required_fields = []

    def start_requests(self) -> Iterable[scrapy.Request]:
        if not self.config:
            yield from super().start_requests()
            return
        for url in self.config.start_urls:
            yield scrapy.Request(url, callback=self.parse, cookies=self.config.request.cookies)

    def parse(self, response: Response) -> Iterable[dict[str, str] | scrapy.Request]:
        if not self.config:
            yield from self._parse_builtin_demo(response)
            return

        self.pages_seen += 1
        for row in response.css(self.config.extract.row_selector):
            item = normalize_row({field.name: extract_value(row, field) for field in self.config.extract.fields})
            yield item
            if self.crawler.stats.get_value("item_scraped_count", 0) + 1 >= self.config.limits.max_items:
                return

        next_css = self.config.crawler.pagination.next_css
        if next_css and self.pages_seen < self.config.limits.max_pages:
            next_href = response.css(next_css).get()
            if next_href:
                yield response.follow(next_href, callback=self.parse, cookies=self.config.request.cookies)

    def _parse_builtin_demo(self, response: Response) -> Iterable[scrapy.Request]:
        for href in response.css("a.card-link::attr(href)").getall():
            yield response.follow(href, callback=self.parse_detail)

    def parse_detail(self, response: Response) -> dict[str, str]:
        return {
            "title": response.css("h1::text").get(default="").strip(),
            "price": response.css(".price::text").get(default="").strip(),
        }
