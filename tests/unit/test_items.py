from scraper.items import ProductItem


def test_product_item_is_flexible_mapping() -> None:
    item = ProductItem(title="Item 1", price="1000", href="/catalog/detail-1.html")
    item["custom_field"] = "kept"
    assert item["title"] == "Item 1"
    assert item["custom_field"] == "kept"
