from __future__ import annotations

from typing import cast

from itemloaders.processors import MapCompose, TakeFirst
from scrapy.loader import ItemLoader

from scraper.items import ProductItem


def clean_text(value: str) -> str:
    return " ".join(value.split())


class ProductLoader(ItemLoader):
    default_item_class = ProductItem
    default_input_processor = MapCompose(clean_text)
    default_output_processor = TakeFirst()


def load_product_item(values: dict[str, str | None]) -> ProductItem:
    loader = ProductLoader(item=ProductItem())
    for field_name, value in values.items():
        loader.add_value(field_name, value or "")
    return cast(ProductItem, loader.load_item())
