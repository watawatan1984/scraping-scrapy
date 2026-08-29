from __future__ import annotations

from collections.abc import AsyncIterator, Iterable
from typing import Any, TypeAlias, cast

import scrapy
from scrapy.http import Response

from scraper.extraction import extract_value
from scraper.loaders import load_product_item
from scraper.models import ScrapyConfig

CookieValue: TypeAlias = str | bytes | bool | float | int
RequestCookies: TypeAlias = dict[str | bytes, CookieValue] | None


class DemoHttpSpider(scrapy.Spider):
    name = "demo_http"
    start_urls = ["http://127.0.0.1:8767/catalog/page-1.html"]

    def __init__(self, config: ScrapyConfig | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.config = config
        self.pages_seen = 0
        if config:
            self.start_urls = config.start_urls
            self.required_fields = [field.name for field in config.extract.fields if field.required]
            self.dedupe_keys = config.output.dedupe_keys
        else:
            self.required_fields = []
            self.dedupe_keys = []
        self._items_seen = 0

    def start_requests(self) -> Iterable[scrapy.Request]:
        if not self.config:
            for url in self.start_urls:
                yield scrapy.Request(url, callback=self.parse)
            return
        cookies = self._cookies()
        for url in self.config.start_urls:
            yield scrapy.Request(url, callback=self.parse, cookies=cookies)

    async def start(self) -> AsyncIterator[scrapy.Request]:
        for request in self.start_requests():
            yield request

    def parse(self, response: Response) -> Iterable[dict[str, str] | scrapy.Request]:
        if not self.config:
            yield from self._parse_builtin_demo(response)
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
                yield response.follow(next_href, callback=self.parse, cookies=self._cookies())

    def _parse_builtin_demo(self, response: Response) -> Iterable[scrapy.Request]:
        for href in response.css("a.card-link::attr(href)").getall():
            yield response.follow(href, callback=self.parse_detail)

    def parse_detail(self, response: Response) -> dict[str, str]:
        return {
            "title": response.css("h1::text").get(default="").strip(),
            "price": response.css(".price::text").get(default="").strip(),
        }

    def _cookies(self) -> RequestCookies:
        if not self.config or not self.config.crawler.cookies_enabled:
            return None
        return cast(RequestCookies, self.config.request.cookies)
