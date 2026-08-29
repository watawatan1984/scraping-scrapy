from pathlib import Path

import pytest

from scraper.config import load_config


def test_load_config_defaults_csv_encoding(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n"
        "  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n"
        "  delay_seconds: 0.1\n"
        "limits:\n"
        "  max_pages: 2\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n"
        "      css: h2::text\n"
        "output:\n"
        "  path: output/items.csv\n",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.output.encoding == "utf-8-sig"
    assert config.logging.level == "INFO"


def test_load_config_resolves_env_only_for_headers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SCRAPER_TEST_TOKEN", "secret-value")
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n"
        "  headers:\n"
        "    Authorization: env:SCRAPER_TEST_TOKEN\n"
        "limits:\n  max_pages: 2\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: output/items.csv\n",
        encoding="utf-8",
    )
    assert load_config(path).request.headers["Authorization"] == "secret-value"


def test_load_config_rejects_missing_env_secret(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n"
        "  headers:\n"
        "    Authorization: env:SCRAPER_TEST_MISSING\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: output/items.csv\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="missing environment variable"):
        load_config(path)


def test_load_config_rejects_literal_header_secret(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "request:\n"
        "  headers:\n"
        "    Authorization: literal-secret\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: output/items.csv\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="must use an env"):
        load_config(path)


def test_load_config_rejects_protected_output_paths(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: examples/expected/results.csv\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="inside the configured output directory"):
        load_config(path)


def test_load_config_requires_output_directory_for_csv(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: items.csv\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="inside the configured output directory"):
        load_config(path)


def test_load_config_rejects_output_path_traversal(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n  path: output/../leak.csv\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="inside the configured output directory"):
        load_config(path)


def test_load_config_rejects_absolute_output_outside_base_dir(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-output.csv"
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        f"output:\n  path: {outside.as_posix()}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="inside the configured output directory"):
        load_config(path)


def test_load_config_rejects_unsupported_output_encoding(tmp_path: Path) -> None:
    path = tmp_path / "example.yaml"
    path.write_text(
        "start_urls:\n  - http://127.0.0.1:8767/catalog/page-1.html\n"
        "extract:\n"
        "  row_selector: .card\n"
        "  fields:\n"
        "    - name: title\n      css: h2::text\n"
        "output:\n"
        "  path: output/items.csv\n"
        "  encoding: utf-16\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="output.encoding"):
        load_config(path)
