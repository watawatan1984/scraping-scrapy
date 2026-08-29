from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


@dataclass(slots=True)
class FieldSpec:
    name: str
    css: str | None = None
    xpath: str | None = None
    kind: str = "text"
    attr: str | None = None
    default: str = ""
    required: bool = False
    multiple: bool = False
    join_with: str = " "


@dataclass(slots=True)
class PaginationSpec:
    next_css: str | None = None


@dataclass(slots=True)
class RequestSpec:
    timeout_seconds: float = 15.0
    delay_seconds: float = 0.25
    max_retries: int = 3
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class LimitsSpec:
    max_pages: int = 3
    max_items: int = 50


@dataclass(slots=True)
class TargetSpec:
    row_selector: str
    fields: list[FieldSpec]


@dataclass(slots=True)
class OutputSpec:
    path: Path
    encoding: str = "utf-8-sig"
    include_header: bool = True
    field_order: list[str] = field(default_factory=list)
    dedupe_keys: list[str] = field(default_factory=list)
    allow_empty: bool = False


@dataclass(slots=True)
class LoggingSpec:
    level: str = "INFO"
    format: str = "%(asctime)s %(levelname)s %(name)s %(message)s"


@dataclass(slots=True)
class CrawlerSpec:
    spider: Literal["http", "crawl", "dynamic"] = "http"
    obey_robots_txt: bool = True
    auto_throttle: bool = True
    cookies_enabled: bool = False
    retry_backoff_seconds: float = 0.5
    user_agent: str = "scraping-scrapy-boilerplate/0.1 (+local-demo)"
    pagination: PaginationSpec = field(default_factory=PaginationSpec)


@dataclass(slots=True)
class ScrapyConfig:
    start_urls: list[str]
    request: RequestSpec
    limits: LimitsSpec
    extract: TargetSpec
    output: OutputSpec
    crawler: CrawlerSpec = field(default_factory=CrawlerSpec)
    logging: LoggingSpec = field(default_factory=LoggingSpec)


@dataclass(slots=True)
class CrawlSummary:
    rows_written: int
    output_path: Path
    pages_seen: int = 0
