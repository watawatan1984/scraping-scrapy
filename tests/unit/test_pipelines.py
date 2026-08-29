import pytest
from scrapy.exceptions import DropItem

from scraper.pipelines import RequiredFieldsPipeline


class SpiderStub:
    required_fields = ["title"]
    dedupe_keys: list[str] = []


def test_required_fields_pipeline_drops_missing_required_value() -> None:
    pipeline = RequiredFieldsPipeline()
    with pytest.raises(DropItem):
        pipeline.process_item({"title": ""}, SpiderStub())


def test_required_fields_pipeline_passes_present_required_value() -> None:
    item = {"title": "Item 1"}
    assert RequiredFieldsPipeline().process_item(item, SpiderStub()) is item


def test_required_fields_pipeline_drops_duplicate_keys() -> None:
    class DedupeSpider:
        required_fields: list[str] = []
        dedupe_keys = ["href"]

    pipeline = RequiredFieldsPipeline()
    pipeline.process_item({"href": "/one"}, DedupeSpider())
    with pytest.raises(DropItem, match="duplicate"):
        pipeline.process_item({"href": "/one"}, DedupeSpider())
