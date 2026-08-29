from pathlib import Path

import pytest

from scraper.config import load_config
from scraper.runner import _validate_output


def _config(tmp_path: Path, allow_empty: bool = False):
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n"
        f"  path: {(tmp_path / 'output/items.csv').as_posix()}\n"
        f"  allow_empty: {str(allow_empty).lower()}\n",
        encoding="utf-8",
    )
    return load_config(path)


def test_validate_output_fails_when_feed_file_is_missing(tmp_path: Path) -> None:
    config = _config(tmp_path)
    with pytest.raises(RuntimeError, match="feed output was not created"):
        _validate_output(
            config.output.path,
            config,
            {"finish_reason": "finished", "feedexport/success_count/FileFeedStorage": 1},
        )


def test_validate_output_fails_when_feed_export_did_not_succeed(tmp_path: Path) -> None:
    config = _config(tmp_path)
    config.output.path.parent.mkdir(parents=True)
    config.output.path.write_text("title\nItem 1\n", encoding="utf-8-sig")
    with pytest.raises(RuntimeError, match="feed export did not report"):
        _validate_output(config.output.path, config, {"finish_reason": "finished"})


def test_validate_output_preserves_explicit_empty_feed(tmp_path: Path) -> None:
    config = _config(tmp_path, allow_empty=True)
    config.output.path.parent.mkdir(parents=True)
    config.output.path.write_text("title\n", encoding="utf-8-sig")
    rows = _validate_output(
        config.output.path,
        config,
        {"finish_reason": "finished", "feedexport/success_count/FileFeedStorage": 1},
    )
    assert rows == 0


def test_validate_output_rejects_implicit_empty_feed(tmp_path: Path) -> None:
    config = _config(tmp_path)
    config.output.path.parent.mkdir(parents=True)
    config.output.path.write_text("title\n", encoding="utf-8-sig")
    with pytest.raises(RuntimeError, match="zero rows"):
        _validate_output(
            config.output.path,
            config,
            {"finish_reason": "finished", "feedexport/success_count/FileFeedStorage": 1},
        )
