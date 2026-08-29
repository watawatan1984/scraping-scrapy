import pytest
from scrapy.exceptions import DropItem

from scraper.pipelines import RequiredFieldsPipeline


def test_required_fields_pipeline_drops_missing_required_value() -> None:
    pipeline = RequiredFieldsPipeline(required_fields=["title"])
    with pytest.raises(DropItem):
        pipeline.process_item({"title": ""})


def test_required_fields_pipeline_passes_present_required_value() -> None:
    item = {"title": "Item 1"}
    assert RequiredFieldsPipeline(required_fields=["title"]).process_item(item) is item


def test_required_fields_pipeline_drops_duplicate_keys() -> None:
    pipeline = RequiredFieldsPipeline(dedupe_keys=["href"])
    pipeline.process_item({"href": "/one"})
    with pytest.raises(DropItem, match="duplicate"):
        pipeline.process_item({"href": "/one"})
