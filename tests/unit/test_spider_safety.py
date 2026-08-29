from __future__ import annotations

from pathlib import Path

from scrapy.http import HtmlResponse, Request

from scraper.config import load_config
from scraper.spiders.crawl_spider import DemoCrawlSpider
from scraper.spiders.http_spider import DemoHttpSpider


def _config(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "example.yaml"
    path.write_text(body, encoding="utf-8")
    return path


def _response(url: str, body: str) -> HtmlResponse:
    request = Request(url)
    return HtmlResponse(url=url, request=request, body=body.encode(), encoding="utf-8")


def test_http_spider_ignores_external_pagination_next(tmp_path: Path) -> None:
    config_path = _config(
        tmp_path,
        "start_urls:\n  - http://example.test/catalog/page-1.html\n"
        "limits:\n  max_pages: 2\n  max_items: 10\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: output/items.csv\n"
        "crawler:\n"
        "  pagination:\n"
        "    next_css: a.next::attr(href)\n",
    )
    spider = DemoHttpSpider(config=load_config(config_path))
    results = list(
        spider.parse(
            _response(
                "http://example.test/catalog/page-1.html",
                '<article class="card"><h2>Item 1</h2></article>'
                '<a class="next" href="https://outside.test/catalog/page-2.html">Next</a>',
            )
        )
    )
    assert all(not isinstance(result, Request) for result in results)


def test_http_spider_ignores_external_builtin_detail_links() -> None:
    spider = DemoHttpSpider()
    results = list(
        spider._parse_builtin_demo(
            _response(
                "http://127.0.0.1:8767/catalog/page-1.html",
                '<a class="card-link" href="/catalog/detail-1.html">Local</a>'
                '<a class="card-link" href="https://outside.test/catalog/detail-2.html">External</a>',
            )
        )
    )
    assert [request.url for request in results] == [
        "http://127.0.0.1:8767/catalog/detail-1.html"
    ]


def test_crawl_spider_rule_requests_ignore_external_detail_and_listing(tmp_path: Path) -> None:
    config_path = _config(
        tmp_path,
        "start_urls:\n  - http://example.test/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: body\n"
        "  fields:\n"
        "    - name: title\n      css: h1::text\n"
        "output:\n  path: output/items.csv\n"
        "crawler:\n  spider: crawl\n",
    )
    spider = DemoCrawlSpider(config=load_config(config_path))
    response = _response(
        "http://example.test/catalog/page-1.html",
        '<a href="/catalog/detail-1.html">Local detail</a>'
        '<a href="https://outside.test/catalog/detail-2.html">External detail</a>'
        '<a href="https://outside.test/catalog/page-2.html">External listing</a>',
    )
    followed = list(spider._requests_to_follow(response))
    assert [request.url for request in followed] == ["http://example.test/catalog/detail-1.html"]
