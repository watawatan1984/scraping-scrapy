import subprocess
import sys
from pathlib import Path

from scraper.config import load_config
from scraper.runner import run_job


def test_run_job_writes_expected_csv(tmp_path: Path, demo_site_url: str) -> None:
    path = tmp_path / "example.yaml"
    output_path = tmp_path / "output/items.csv"
    path.write_text(
        f"start_urls:\n  - {demo_site_url}/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n"
        "limits:\n  max_pages: 2\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "    - name: price\n      css: .price::text\n"
        "    - name: href\n      css: a::attr(href)\n      kind: url\n"
        f"output:\n  path: {output_path.as_posix()}\n"
        "  field_order: [title, price, href]\n"
        "crawler:\n"
        "  obey_robots_txt: true\n"
        "  auto_throttle: true\n"
        "  pagination:\n"
        "    next_css: a.next::attr(href)\n",
        encoding="utf-8",
    )
    summary = run_job(load_config(path))
    assert summary.rows_written == 2
    assert output_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert output_path.read_text(encoding="utf-8-sig") == Path(
        "examples/expected/results.csv"
    ).read_text(encoding="utf-8-sig")


def test_crawl_spider_enforces_page_and_item_limits(tmp_path: Path, demo_site_url: str) -> None:
    config_path = tmp_path / "crawl.yaml"
    output_path = tmp_path / "output/crawl-items.csv"
    config_path.write_text(
        f"start_urls:\n  - {demo_site_url}/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n"
        "limits:\n  max_pages: 1\n  max_items: 1\n"
        "extract:\n"
        "  row_selector: body\n"
        "  fields:\n"
        "    - name: title\n      css: h1::text\n"
        "    - name: price\n      css: .price::text\n"
        f"output:\n  path: {output_path.as_posix()}\n"
        "  field_order: [title, price]\n"
        "crawler:\n"
        "  spider: crawl\n"
        "  obey_robots_txt: true\n"
        "  auto_throttle: true\n"
        "  pagination:\n"
        "    next_css: a.next::attr(href)\n"
        "logging:\n  level: DEBUG\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "scraper", "--config", str(config_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1 rows written" in result.stdout
    assert output_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert output_path.read_text(encoding="utf-8-sig").splitlines() == [
        "title,price",
        'Item 1,"1,000 JPY"',
    ]
    assert "/catalog/detail-1.html" in result.stderr
    assert "/catalog/page-2.html" not in result.stderr


def test_crawl_spider_extracts_only_detail_pages_with_multiple_listing_pages(
    tmp_path: Path, demo_site_url: str
) -> None:
    config_path = tmp_path / "crawl-detail-only.yaml"
    output_path = tmp_path / "output/crawl-detail-only.csv"
    config_path.write_text(
        f"start_urls:\n  - {demo_site_url}/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n"
        "limits:\n  max_pages: 2\n  max_items: 2\n"
        "extract:\n"
        "  row_selector: body\n"
        "  fields:\n"
        "    - name: title\n      css: h1::text\n"
        "    - name: price\n      css: .price::text\n"
        f"output:\n  path: {output_path.as_posix()}\n"
        "  field_order: [title, price]\n"
        "crawler:\n"
        "  spider: crawl\n"
        "  obey_robots_txt: true\n"
        "  auto_throttle: true\n"
        "logging:\n  level: DEBUG\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "scraper", "--config", str(config_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "2 rows written" in result.stdout
    assert "/catalog/detail-1.html" in result.stderr
    assert "/catalog/page-2.html" in result.stderr
    assert "/catalog/detail-2.html" in result.stderr
    assert "/catalog/page-3.html" not in result.stderr
    assert output_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert output_path.read_text(encoding="utf-8-sig").splitlines() == [
        "title,price",
        'Item 1,"1,000 JPY"',
        'Item 2,"2,000 JPY"',
    ]


def test_explicit_empty_feed_is_successful(tmp_path: Path, demo_site_url: str) -> None:
    config_path = tmp_path / "empty.yaml"
    output_path = tmp_path / "output/empty.csv"
    config_path.write_text(
        f"start_urls:\n  - {demo_site_url}/catalog/page-1.html\n"
        "request:\n  delay_seconds: 0.0\n"
        "limits:\n  max_pages: 1\n  max_items: 1\n"
        "extract:\n"
        "  row_selector: .missing-card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        f"output:\n  path: {output_path.as_posix()}\n"
        "  allow_empty: true\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "scraper", "--config", str(config_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "0 rows written" in result.stdout
    assert output_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert output_path.read_text(encoding="utf-8-sig").splitlines() == ["title"]
