from __future__ import annotations

import csv
import importlib
import importlib.util
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

import pytest
from scrapy.http import HtmlResponse


def load_target() -> ModuleType:
    module_name = "scraper.yahoo_finance_history"
    assert importlib.util.find_spec(module_name) is not None, (
        "Yahoo!ファイナンス実践例のモジュールがまだ実装されていません"
    )
    return importlib.import_module(module_name)


def history_response() -> HtmlResponse:
    return HtmlResponse(
        url="https://finance.yahoo.co.jp/quote/7203.T/history",
        body=Path("tests/fixtures/yahoo_finance_history.html").read_bytes(),
        encoding="utf-8",
    )


def test_parse_history_response_extracts_latest_completed_trading_day() -> None:
    target = load_target()
    record = target.parse_history_response(
        history_response(),
        stock_code="7203.T",
        executed_at=datetime(2026, 8, 29, 0, 15, tzinfo=UTC),
    )

    assert record.stock_code == "7203.T"
    assert record.trade_date == "2026-08-28"
    assert record.previous_close == "3116.5"
    assert record.volume == 24_831_800
    assert record.executed_at == "2026-08-29T09:15:00+09:00"


def test_parse_history_response_rejects_a_table_without_required_headers() -> None:
    target = load_target()
    response = HtmlResponse(
        url="https://finance.yahoo.co.jp/quote/7203.T/history",
        body="<table><tr><th>日付</th><th>終値</th></tr><tr><td>2026/8/28</td><td>1</td></tr></table>".encode(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="出来高"):
        target.parse_history_response(
            response,
            stock_code="7203.T",
            executed_at=datetime(2026, 8, 29, tzinfo=UTC),
        )


def test_append_unique_records_uses_stock_code_and_trade_date_across_runs(
    tmp_path: Path,
) -> None:
    target = load_target()
    output_path = tmp_path / "prices.csv"
    first = target.StockRecord("7203.T", "2026-08-28", "3116", 24_831_800, "first")
    duplicate = target.StockRecord("7203.T", "2026-08-28", "9999", 1, "second")
    next_day = target.StockRecord("7203.T", "2026-08-29", "3120", 20_000_000, "second")

    first_summary = target.append_unique_records(output_path, [first])
    second_summary = target.append_unique_records(output_path, [duplicate, next_day])

    assert (first_summary.added, first_summary.skipped) == (1, 0)
    assert (second_summary.added, second_summary.skipped) == (1, 1)
    with output_path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows == [
        {
            "stock_code": "7203.T",
            "trade_date": "2026-08-28",
            "previous_close": "3116",
            "volume": "24831800",
            "executed_at": "first",
        },
        {
            "stock_code": "7203.T",
            "trade_date": "2026-08-29",
            "previous_close": "3120",
            "volume": "20000000",
            "executed_at": "second",
        },
    ]


def test_build_history_url_accepts_market_suffix_and_rejects_url_injection() -> None:
    target = load_target()

    assert (
        target.build_history_url("6501.T")
        == "https://finance.yahoo.co.jp/quote/6501.T/history"
    )
    with pytest.raises(ValueError, match="stock code"):
        target.build_history_url("https://example.com/")


def test_spider_collects_one_record_from_each_response() -> None:
    target = load_target()
    spider_class = getattr(target, "YahooFinanceHistorySpider", None)
    assert spider_class is not None, "ライブ取得を行うScrapy Spiderがまだ実装されていません"
    records: list[object] = []
    spider = spider_class(
        stock_codes=["7203.T"],
        records=records,
        executed_at=datetime(2026, 8, 29, 0, 15, tzinfo=UTC),
    )

    requests = list(spider.start_requests())
    spider.parse(history_response())

    assert [request.url for request in requests] == [
        "https://finance.yahoo.co.jp/quote/7203.T/history"
    ]
    assert len(records) == 1
    assert records[0].stock_code == "7203.T"


def test_parse_arguments_defaults_to_three_approved_codes_and_local_artifact() -> None:
    target = load_target()
    parse_arguments = getattr(target, "parse_arguments", None)
    assert parse_arguments is not None, "実行可能なCLI引数処理がまだ実装されていません"

    arguments = parse_arguments([])

    assert arguments.stock_codes == ["7203.T", "6501.T", "9104.T"]
    assert arguments.output == Path(".artifacts/yahoo-finance-history.csv")
    assert arguments.delay_seconds == 2.0
