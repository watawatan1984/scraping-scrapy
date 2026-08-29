from pathlib import Path

from scraper.config import load_config
from scraper.settings import build_scrapy_settings


def test_build_scrapy_settings_uses_safe_defaults(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n  max_retries: 2\n"
        "limits:\n  max_pages: 2\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        f"output:\n  path: {(tmp_path / 'output/items.csv').as_posix()}\n",
        encoding="utf-8",
    )
    settings = build_scrapy_settings(load_config(path))
    assert settings["ROBOTSTXT_OBEY"] is True
    assert settings["AUTOTHROTTLE_ENABLED"] is True
    assert settings["AUTOTHROTTLE_START_DELAY"] == 0.0
    assert settings["COOKIES_ENABLED"] is False
    assert settings["RETRY_ENABLED"] is True
    assert settings["RETRY_HTTP_CODES"] == [500, 502, 503, 504, 522, 524, 408, 429]
    assert settings["RETRY_TIMES"] == 2
    assert settings["RETRY_BACKOFF_BASE"] == 0.5
    assert (
        settings["DOWNLOADER_MIDDLEWARES"]["scrapy.downloadermiddlewares.retry.RetryMiddleware"]
        is None
    )
    assert settings["DOWNLOADER_MIDDLEWARES"]["scraper.retry.RetryBackoffMiddleware"] == 550
    assert settings["FEEDS"]
    assert "DOWNLOAD_HANDLERS" not in settings


def test_build_scrapy_settings_wires_playwright_for_dynamic_spider(tmp_path: Path) -> None:
    path = tmp_path / "dynamic.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        f"output:\n  path: {(tmp_path / 'output/items.csv').as_posix()}\n"
        "crawler:\n  spider: dynamic\n",
        encoding="utf-8",
    )
    settings = build_scrapy_settings(load_config(path))
    assert settings["DOWNLOAD_HANDLERS"] == {
        "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    }
    assert settings["TWISTED_REACTOR"] == "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
    assert settings["PLAYWRIGHT_BROWSER_TYPE"] == "chromium"
