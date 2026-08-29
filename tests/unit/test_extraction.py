from pathlib import Path

from scrapy.http import HtmlResponse

from scraper.extraction import extract_value, normalize_row
from scraper.models import FieldSpec


def test_extract_value_handles_css_xpath_and_attributes() -> None:
    response = HtmlResponse(
        url="http://127.0.0.1:8767/catalog/page-1.html",
        body=Path("tests/fixtures/demo_site/catalog/page-1.html").read_bytes(),
        encoding="utf-8",
    )
    row = response.css(".card")[0]
    assert extract_value(row, FieldSpec(name="title", css="h2::text")) == "Item 1"
    assert (
        extract_value(row, FieldSpec(name="href", xpath=".//a/@href")) == "/catalog/detail-1.html"
    )


def test_extract_value_joins_multiple_and_applies_default() -> None:
    response = HtmlResponse(
        url="http://example.test/",
        body=b"<main><span>A</span><span> B </span></main>",
        encoding="utf-8",
    )
    assert (
        extract_value(
            response, FieldSpec(name="tags", css="span::text", multiple=True, join_with=", ")
        )
        == "A, B"
    )
    assert (
        extract_value(response, FieldSpec(name="missing", css=".missing::text", default="n/a"))
        == "n/a"
    )


def test_normalize_row_collapses_whitespace_and_none() -> None:
    assert normalize_row({"title": "  A\n B  ", "price": None}) == {"title": "A B", "price": ""}
