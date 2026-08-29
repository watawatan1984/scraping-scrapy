from __future__ import annotations

from pathlib import Path

from scraper.models import ScrapyConfig


def build_scrapy_settings(config: ScrapyConfig) -> dict[str, object]:
    output_path = Path(config.output.path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    settings: dict[str, object] = {
        "ROBOTSTXT_OBEY": config.crawler.obey_robots_txt,
        "AUTOTHROTTLE_ENABLED": config.crawler.auto_throttle,
        "AUTOTHROTTLE_START_DELAY": config.request.delay_seconds,
        "RETRY_ENABLED": True,
        "RETRY_HTTP_CODES": [500, 502, 503, 504, 522, 524, 408, 429],
        "RETRY_TIMES": config.request.max_retries,
        "RETRY_BACKOFF_BASE": config.crawler.retry_backoff_seconds,
        "DOWNLOAD_TIMEOUT": config.request.timeout_seconds,
        "DOWNLOAD_DELAY": config.request.delay_seconds,
        "DOWNLOADER_MIDDLEWARES": {
            "scrapy.downloadermiddlewares.retry.RetryMiddleware": None,
            "scraper.retry.RetryBackoffMiddleware": 550,
        },
        "COOKIES_ENABLED": config.crawler.cookies_enabled,
        "USER_AGENT": config.crawler.user_agent,
        "DEFAULT_REQUEST_HEADERS": config.request.headers,
        "ITEM_PIPELINES": {"scraper.pipelines.RequiredFieldsPipeline": 300},
        "LOG_LEVEL": config.logging.level,
        "LOG_FORMAT": config.logging.format,
        "FEED_STORE_EMPTY": config.output.allow_empty,
        "FEEDS": {
            str(output_path): {
                "format": "csv",
                "encoding": config.output.encoding,
                "fields": config.output.field_order,
                "include_headers_line": config.output.include_header,
                "overwrite": True,
            }
        },
    }
    if config.crawler.spider == "dynamic":
        settings.update(
            {
                "DOWNLOAD_HANDLERS": {
                    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
                    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
                },
                "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
                "PLAYWRIGHT_BROWSER_TYPE": "chromium",
            }
        )
    return settings
