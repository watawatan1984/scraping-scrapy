from __future__ import annotations

from itemadapter import ItemAdapter
from scrapy.crawler import Crawler
from scrapy.exceptions import DropItem


class RequiredFieldsPipeline:
    def __init__(
        self,
        crawler: Crawler | None = None,
        required_fields: list[str] | None = None,
        dedupe_keys: list[str] | None = None,
    ) -> None:
        self._crawler = crawler
        self._required_fields = required_fields
        self._dedupe_keys = dedupe_keys
        self._seen_keys: set[tuple[str, ...]] = set()

    @classmethod
    def from_crawler(cls, crawler: Crawler) -> RequiredFieldsPipeline:
        return cls(crawler=crawler)

    def process_item(self, item: object) -> object:
        adapter = ItemAdapter(item)
        spider = getattr(self._crawler, "spider", None)
        required = self._required_fields or getattr(spider, "required_fields", [])
        for field_name in required:
            if not adapter.get(field_name):
                raise DropItem(f"missing required field: {field_name}")
        dedupe_keys = self._dedupe_keys or getattr(spider, "dedupe_keys", [])
        if dedupe_keys:
            key = tuple(str(adapter.get(field_name, "")) for field_name in dedupe_keys)
            if key in self._seen_keys:
                raise DropItem(f"duplicate item for keys: {', '.join(dedupe_keys)}")
            self._seen_keys.add(key)
        return item
