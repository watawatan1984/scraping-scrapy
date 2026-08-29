from __future__ import annotations

from pathlib import Path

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
    process.crawl(spider_cls, config=config)
    process.start()
    rows = _count_rows(output_path, config.output.encoding, config.output.include_header)
    return CrawlSummary(rows_written=rows, output_path=output_path)


def _count_rows(path: Path, encoding: str, include_header: bool) -> int:
    if not path.exists():
        return 0
    lines = path.read_text(encoding=encoding).splitlines()
    if include_header and lines:
        return len(lines) - 1
    return len(lines)
