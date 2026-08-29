from __future__ import annotations

from itemloaders.processors import MapCompose, TakeFirst
from scrapy.loader import ItemLoader

from scraper.items import ProductItem


def clean_text(value: str) -> str:
    return " ".join(value.split())


class ProductLoader(ItemLoader):
    default_item_class = ProductItem
    default_input_processor = MapCompose(clean_text)
    default_output_processor = TakeFirst()
