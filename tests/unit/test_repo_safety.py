from __future__ import annotations

import re
import subprocess
from pathlib import Path


def test_secret_patterns_are_not_present_in_tracked_files() -> None:
    tracked = subprocess.run(
        ["git", "ls-files"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    forbidden_paths = re.compile(
        r"(^|/)(\.env(\..*)?|.*("
        r"cookie|cookies|profile|profiles|token|tokens|secret|secrets|credential|credentials"
        r").*)$",
        re.I,
    )
    assert not any(forbidden_paths.search(relpath) for relpath in tracked)

    source_files = [
        path
        for path in tracked
        if Path(path).suffix in {".py", ".toml", ".yml", ".yaml", ".ini", ".json"}
        and not path.startswith("README")
    ]
    assignment = re.compile(
        r"(?i)\b(api[_-]?key|secret|token|password|cookie|session|bearer)\b"
        r"\s*[:=]\s*['\"][^'\"]{12,}['\"]"
    )
    for relpath in source_files:
        text = Path(relpath).read_text(encoding="utf-8", errors="ignore")
        assert not assignment.search(text)


def test_readme_mentions_boilerplate_and_utf8_sig() -> None:
    text = Path("README.md").read_text(encoding="utf-8").lower()
    assert "boilerplate" in text
    assert "utf-8-sig" in text
    assert "python --version" in text
    assert "python -m venv .venv" in text
    assert "py -3.11 -m venv .venv" not in text


def test_expected_csv_fixture_matches_three_column_contract() -> None:
    data = Path("examples/expected/results.csv").read_bytes()
    assert data.startswith(b"\xef\xbb\xbf")
    assert data.decode("utf-8-sig").splitlines() == [
        "title,price,href",
        'Item 1,"1,000 JPY",http://127.0.0.1:8767/catalog/detail-1.html',
        'Item 2,"2,000 JPY",http://127.0.0.1:8767/catalog/detail-2.html',
    ]
