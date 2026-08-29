from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from scraper.extraction import extract_value, normalize_row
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

    def parse_listing(self, response: Response) -> Iterable[dict[str, str]]:
        if not self.config:
            return
        for row in response.css(self.config.extract.row_selector):
            yield normalize_row(
                {
                    field.name: extract_value(row, field, base_url=response.url)
                    for field in self.config.extract.fields
                }
            )

    def parse_detail(self, response: Response) -> dict[str, str]:
        return {
            "title": response.css("h1::text").get(default="").strip(),
            "price": response.css(".price::text").get(default="").strip(),
        }
