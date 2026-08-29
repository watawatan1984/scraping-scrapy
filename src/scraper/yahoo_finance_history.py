from __future__ import annotations

import argparse
import csv
import re
import sys
from collections.abc import AsyncIterator, Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import scrapy
from parsel import Selector
from scrapy.crawler import CrawlerProcess
from scrapy.http import Response
from twisted.python.failure import Failure

CSV_FIELDS = ("stock_code", "trade_date", "previous_close", "volume", "executed_at")
JST = timezone(timedelta(hours=9), name="JST")
STOCK_CODE_PATTERN = re.compile(r"^[0-9]{4}\.[A-Z]+$")
STOCK_CODE_FROM_URL = re.compile(r"/quote/([0-9]{4}\.[A-Z]+)/history(?:[/?#]|$)")
DEFAULT_STOCK_CODES = ("7203.T", "6501.T", "9104.T")
DEFAULT_OUTPUT = Path(".artifacts/yahoo-finance-history.csv")
USER_AGENT = "scraping-scrapy tutorial/0.1 (+https://github.com/watawatan1984/scraping-scrapy)"


@dataclass(frozen=True, slots=True)
class StockRecord:
    stock_code: str
    trade_date: str
    previous_close: str
    volume: int
    executed_at: str


@dataclass(frozen=True, slots=True)
class WriteSummary:
    added: int
    skipped: int


class YahooFinanceHistorySpider(scrapy.Spider):
    name = "yahoo_finance_history"
    allowed_domains = ["finance.yahoo.co.jp"]

    def __init__(
        self,
        *,
        stock_codes: Sequence[str],
        records: list[StockRecord],
        executed_at: datetime,
        failures: list[str] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.stock_codes = [code.strip().upper() for code in stock_codes]
        self.records = records
        self.executed_at = executed_at
        self.failures = failures if failures is not None else []

    def start_requests(self) -> Iterable[scrapy.Request]:
        for stock_code in self.stock_codes:
            yield scrapy.Request(
                build_history_url(stock_code),
                callback=self.parse,
                errback=self.handle_failure,
                dont_filter=True,
            )

    async def start(self) -> AsyncIterator[scrapy.Request]:
        for request in self.start_requests():
            yield request

    def parse(self, response: Response) -> None:
        stock_code = _stock_code_from_url(response.url)
        self.records.append(
            parse_history_response(
                response,
                stock_code=stock_code,
                executed_at=self.executed_at,
            )
        )

    def handle_failure(self, failure: Failure) -> None:
        self.failures.append(failure.getErrorMessage())


def build_history_url(stock_code: str) -> str:
    normalized = stock_code.strip().upper()
    if not STOCK_CODE_PATTERN.fullmatch(normalized):
        raise ValueError(f"invalid stock code: {stock_code!r}")
    return f"https://finance.yahoo.co.jp/quote/{normalized}/history"


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Yahoo!ファイナンスの直近取引日データをCSVへ重複なく保存します。"
    )
    parser.add_argument(
        "--stock-code",
        dest="stock_codes",
        nargs="+",
        default=list(DEFAULT_STOCK_CODES),
        help="取得する銘柄コード（既定: 7203.T 6501.T 9104.T）",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--delay-seconds", type=float, default=2.0)
    parser.add_argument("--timeout-seconds", type=float, default=30.0)
    return parser.parse_args(argv)


def crawl_stock_records(
    stock_codes: Sequence[str],
    *,
    delay_seconds: float,
    timeout_seconds: float,
) -> list[StockRecord]:
    if delay_seconds < 1.0:
        raise ValueError("delay_seconds must be at least 1.0")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    normalized_codes = [code.strip().upper() for code in stock_codes]
    for stock_code in normalized_codes:
        build_history_url(stock_code)

    records: list[StockRecord] = []
    failures: list[str] = []
    process = CrawlerProcess(
        settings={
            "ROBOTSTXT_OBEY": True,
            "CONCURRENT_REQUESTS": 1,
            "DOWNLOAD_DELAY": delay_seconds,
            "DOWNLOAD_TIMEOUT": timeout_seconds,
            "RETRY_TIMES": 1,
            "COOKIES_ENABLED": False,
            "TELNETCONSOLE_ENABLED": False,
            "USER_AGENT": USER_AGENT,
            "LOG_LEVEL": "INFO",
        }
    )
    process.crawl(
        YahooFinanceHistorySpider,
        stock_codes=normalized_codes,
        records=records,
        executed_at=datetime.now(UTC),
        failures=failures,
    )
    process.start()
    if failures:
        raise RuntimeError(f"crawl failed: {'; '.join(failures)}")
    if len(records) != len(normalized_codes):
        raise RuntimeError(
            f"expected {len(normalized_codes)} records but received {len(records)}"
        )
    return records


def main(argv: Sequence[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    try:
        records = crawl_stock_records(
            arguments.stock_codes,
            delay_seconds=arguments.delay_seconds,
            timeout_seconds=arguments.timeout_seconds,
        )
        summary = append_unique_records(arguments.output, records)
    except (RuntimeError, ValueError) as error:
        print(f"error={error}", file=sys.stderr)
        return 1
    print(
        f"fetched={len(records)} added={summary.added} skipped={summary.skipped} "
        f"output={arguments.output}"
    )
    return 0


def parse_history_response(
    response: Response,
    *,
    stock_code: str,
    executed_at: datetime,
) -> StockRecord:
    table = response.xpath(
        "//table[.//th[normalize-space(.)='日付'] "
        "and .//th[normalize-space(.)='終値'] "
        "and .//th[normalize-space(.)='出来高']]"
    )
    if not table:
        headers = _all_headers(response)
        missing = [name for name in ("日付", "終値", "出来高") if name not in headers]
        detail = ", ".join(missing) if missing else "株価時系列"
        raise ValueError(f"required Yahoo! Finance table header not found: {detail}")

    header_rows = table[0].xpath(".//thead/tr[1]")
    if not header_rows:
        raise ValueError("Yahoo! Finance history table has no header row")
    header_cells = header_rows[0].xpath("./th | ./td")
    headers = [_cell_text(cell) for cell in header_cells]
    missing = [name for name in ("日付", "終値", "出来高") if name not in headers]
    if missing:
        raise ValueError(f"required Yahoo! Finance table header not found: {', '.join(missing)}")

    rows = table[0].xpath(".//tbody/tr[td or th]")
    if not rows:
        raise ValueError("Yahoo! Finance history table has no data rows")
    values = [_cell_text(cell) for cell in rows[0].xpath("./th | ./td")]
    if len(values) != len(headers):
        raise ValueError("Yahoo! Finance history row does not match its header")

    by_header = dict(zip(headers, values, strict=True))
    trade_date = datetime.strptime(by_header["日付"], "%Y/%m/%d").date().isoformat()
    close = _decimal_text(by_header["終値"])
    volume = _integer(by_header["出来高"])
    if executed_at.tzinfo is None:
        raise ValueError("executed_at must be timezone-aware")

    return StockRecord(
        stock_code=stock_code.strip().upper(),
        trade_date=trade_date,
        previous_close=close,
        volume=volume,
        executed_at=executed_at.astimezone(JST).isoformat(timespec="seconds"),
    )


def append_unique_records(path: Path, records: Iterable[StockRecord]) -> WriteSummary:
    path = Path(path)
    existing_keys: set[tuple[str, str]] = set()
    file_exists = path.exists() and path.stat().st_size > 0
    if file_exists:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if tuple(reader.fieldnames or ()) != CSV_FIELDS:
                raise ValueError(f"unexpected CSV header: {reader.fieldnames}")
            existing_keys.update((row["stock_code"], row["trade_date"]) for row in reader)

    unique_records: list[StockRecord] = []
    skipped = 0
    for record in records:
        key = (record.stock_code, record.trade_date)
        if key in existing_keys:
            skipped += 1
            continue
        existing_keys.add(key)
        unique_records.append(record)

    if unique_records:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            if not file_exists:
                writer.writeheader()
            writer.writerows(asdict(record) for record in unique_records)

    return WriteSummary(added=len(unique_records), skipped=skipped)


def _all_headers(response: Response) -> list[str]:
    return [_cell_text(cell) for cell in response.xpath("//th")]


def _cell_text(cell: Selector) -> str:
    text_nodes = cell.xpath(".//text()").getall()
    return " ".join(" ".join(text_nodes).split())


def _stock_code_from_url(url: str) -> str:
    match = STOCK_CODE_FROM_URL.search(url)
    if not match:
        raise ValueError(f"stock code not found in Yahoo! Finance URL: {url}")
    return match.group(1)


def _decimal_text(value: str) -> str:
    try:
        decimal_value = Decimal(value.replace(",", "").strip())
    except InvalidOperation as error:
        raise ValueError(f"invalid closing price: {value!r}") from error
    return format(decimal_value, "f")


def _integer(value: str) -> int:
    normalized = value.replace(",", "").strip()
    if not normalized.isdigit():
        raise ValueError(f"invalid volume: {value!r}")
    return int(normalized)


if __name__ == "__main__":
    raise SystemExit(main())
