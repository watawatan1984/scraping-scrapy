from itemadapter import ItemAdapter

from scraper.items import ProductItem


def test_product_item_fields() -> None:
    item = ProductItem(title="Item 1", price="1000", href="/catalog/detail-1.html")
    adapter = ItemAdapter(item)
    assert adapter["title"] == "Item 1"
    assert sorted(adapter.field_names()) == ["href", "price", "title"]
