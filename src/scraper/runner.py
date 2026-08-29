from __future__ import annotations

from pathlib import Path
from typing import Any

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from scraper.models import CrawlSummary, ScrapyConfig
from scraper.settings import build_scrapy_settings
from scraper.spiders.crawl_spider import DemoCrawlSpider
from scraper.spiders.dynamic_example import DynamicExampleSpider
from scraper.spiders.http_spider import DemoHttpSpider


def run_job(config: ScrapyConfig) -> CrawlSummary:
    spider_cls = {
        "http": DemoHttpSpider,
        "crawl": DemoCrawlSpider,
        "dynamic": DynamicExampleSpider,
    }[config.crawler.spider]
    output_path = Path(config.output.path)
    settings = get_project_settings()
    settings.setdict(build_scrapy_settings(config), priority="cmdline")
    process = CrawlerProcess(settings)
    crawler = process.create_crawler(spider_cls)
    process.crawl(crawler, config=config)
    process.start()
    stats = crawler.stats.get_stats()
    rows = _validate_output(output_path, config, stats)
    return CrawlSummary(
        rows_written=rows,
        output_path=output_path,
        pages_seen=int(stats.get("response_received_count", 0)),
    )


def _count_rows(path: Path, encoding: str, include_header: bool) -> int:
    if not path.exists():
        return 0
    lines = path.read_text(encoding=encoding).splitlines()
    if include_header and lines:
        return len(lines) - 1
    return len(lines)


def _validate_output(path: Path, config: ScrapyConfig, stats: dict[str, Any]) -> int:
    finish_reason = stats.get("finish_reason")
    if finish_reason != "finished":
        raise RuntimeError(f"crawl did not finish successfully: {finish_reason}")

    if int(stats.get("feedexport/success_count/FileFeedStorage", 0)) < 1:
        raise RuntimeError("feed export did not report a successful file write")

    if not path.exists():
        raise RuntimeError(f"feed output was not created: {path}")

    if config.output.allow_empty and path.stat().st_size == 0 and config.output.include_header:
        path.write_text(",".join(config.output.field_order) + "\n", encoding=config.output.encoding)

    rows = _count_rows(path, config.output.encoding, config.output.include_header)
    if rows == 0 and not config.output.allow_empty:
        raise RuntimeError("crawl produced zero rows; set output.allow_empty=true to allow this")
    return rows
