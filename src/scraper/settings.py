from __future__ import annotations

from pathlib import Path

from scraper.models import ScrapyConfig


def build_scrapy_settings(config: ScrapyConfig) -> dict[str, object]:
    output_path = Path(config.output.path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return {
        "ROBOTSTXT_OBEY": config.crawler.obey_robots_txt,
        "AUTOTHROTTLE_ENABLED": config.crawler.auto_throttle,
        "RETRY_ENABLED": True,
        "RETRY_TIMES": config.request.max_retries,
        "DOWNLOAD_TIMEOUT": config.request.timeout_seconds,
        "DOWNLOAD_DELAY": config.request.delay_seconds,
        "COOKIES_ENABLED": config.crawler.cookies_enabled,
        "USER_AGENT": config.crawler.user_agent,
        "DEFAULT_REQUEST_HEADERS": config.request.headers,
        "ITEM_PIPELINES": {"scraper.pipelines.RequiredFieldsPipeline": 300},
        "LOG_LEVEL": config.logging.level,
        "LOG_FORMAT": config.logging.format,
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
