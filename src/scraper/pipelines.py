from __future__ import annotations

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


class RequiredFieldsPipeline:
    def process_item(self, item: object, spider: object) -> object:
        adapter = ItemAdapter(item)
        required = getattr(spider, "required_fields", [])
        for field_name in required:
            if not adapter.get(field_name):
                raise DropItem(f"missing required field: {field_name}")
        return item
