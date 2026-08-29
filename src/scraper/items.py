from __future__ import annotations

import scrapy


class ProductItem(scrapy.Item):
    title = scrapy.Field()
    price = scrapy.Field()
    href = scrapy.Field()
