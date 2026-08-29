from __future__ import annotations

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


class RequiredFieldsPipeline:
    def __init__(self) -> None:
        self._seen_keys: set[tuple[str, ...]] = set()

    def process_item(self, item: object, spider: object) -> object:
        adapter = ItemAdapter(item)
        required = getattr(spider, "required_fields", [])
        for field_name in required:
            if not adapter.get(field_name):
                raise DropItem(f"missing required field: {field_name}")
        dedupe_keys = getattr(spider, "dedupe_keys", [])
        if dedupe_keys:
            key = tuple(str(adapter.get(field_name, "")) for field_name in dedupe_keys)
            if key in self._seen_keys:
                raise DropItem(f"duplicate item for keys: {', '.join(dedupe_keys)}")
            self._seen_keys.add(key)
        return item
