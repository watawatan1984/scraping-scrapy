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
from scraper.spiders.safety import allowed_domains, allowed_origins, is_same_origin_url


class DemoCrawlSpider(CrawlSpider):
    name = "demo_crawl"
    listing_rule_index = 0
    detail_rule_index = 1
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
            self.allowed_domains = allowed_domains(config.start_urls)
            self._allowed_origins = allowed_origins(config.start_urls)
            self.required_fields = [field.name for field in config.extract.fields if field.required]
            self.dedupe_keys = config.output.dedupe_keys
        else:
            self._allowed_origins = allowed_origins(self.start_urls)
            self.required_fields = []
            self.dedupe_keys = []
        self.pages_seen = 0
        self._items_seen = 0

    def start_requests(self) -> Iterable[Request]:
        for url in self.start_urls:
            yield Request(url, callback=self._parse)

    async def start(self) -> AsyncIterator[Request]:
        for request in self.start_requests():
            yield request

    def _requests_to_follow(self, response: Response) -> Iterable[Request]:
        for request in super()._requests_to_follow(response):
            if request is not None and self._can_follow_rule_request(request):
                yield request

    def parse_start_url(self, response: Response, **kwargs: Any) -> Iterable[dict[str, str]]:
        if not self.config:
            return ()
        if not self._can_parse_listing_page():
            return ()
        self.pages_seen += 1
        return ()

    def parse_listing(self, response: Response) -> Iterable[dict[str, str]]:
        if not self.config:
            return ()
        if not self._can_parse_listing_page():
            return ()
        self.pages_seen += 1
        return ()

    def parse_detail(self, response: Response) -> dict[str, str] | None:
        if not self.config:
            return {
                "title": response.css("h1::text").get(default="").strip(),
                "price": response.css(".price::text").get(default="").strip(),
            }
        if not self._can_scrape_item():
            return None
        rows = response.css(self.config.extract.row_selector)
        if not rows:
            return None
        return self._extract_item(response, rows[0])

    def _extract_item(self, response: Response, row: Any) -> dict[str, str]:
        assert self.config is not None
        item = load_product_item(
            {
                field.name: extract_value(row, field, base_url=response.url)
                for field in self.config.extract.fields
            }
        )
        self._items_seen += 1
        return item

    def _can_parse_listing_page(self) -> bool:
        if not self.config:
            return True
        return self.pages_seen < self.config.limits.max_pages

    def _can_scrape_item(self) -> bool:
        if not self.config:
            return True
        return self._items_seen < self.config.limits.max_items

    def _can_follow_rule_request(self, request: Request) -> bool:
        if not is_same_origin_url(request.url, request.url, self._allowed_origins):
            return False
        if not self.config:
            return True
        rule_index = int(request.meta.get("rule", -1))
        if rule_index == self.listing_rule_index:
            return self._can_parse_listing_page()
        if rule_index == self.detail_rule_index:
            return self._can_scrape_item()
        return True
