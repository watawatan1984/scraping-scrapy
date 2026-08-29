from scraper.loaders import ProductLoader


def test_product_loader_normalizes_whitespace() -> None:
    loader = ProductLoader()
    loader.add_value("title", "  Item\n 1 ")
    loader.add_value("price", "  1,000 JPY ")
    item = loader.load_item()
    assert item["title"] == "Item 1"
    assert item["price"] == "1,000 JPY"


def test_product_loader_accepts_configured_custom_fields() -> None:
    loader = ProductLoader()
    loader.add_value("sku", "  ABC-123  ")
    item = loader.load_item()
    assert item["sku"] == "ABC-123"
