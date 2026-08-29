from __future__ import annotations

import os
import re
import subprocess
import tomllib
from pathlib import Path

SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|secret|token|password|cookie|session|bearer)\b"
    r"\s*[:=]\s*['\"][^'\"]{12,}['\"]"
)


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

    for relpath in _source_files(tracked):
        text = Path(relpath).read_text(encoding="utf-8", errors="ignore")
        assert not SECRET_ASSIGNMENT.search(text)

    for relpath, text in _git_index_source_blobs(Path.cwd()):
        assert not SECRET_ASSIGNMENT.search(text), relpath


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


def test_pyproject_matches_release_entrypoint_and_dependency_contract() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["build-system"]["requires"] == ["setuptools>=69", "wheel"]
    assert pyproject["project"]["dependencies"] == ["scrapy>=2.18,<3", "PyYAML>=6,<7"]
    assert pyproject["project"]["optional-dependencies"]["dev"] == [
        "pytest>=8,<9",
        "ruff>=0.6,<1",
        "mypy>=1.11,<2",
        "types-PyYAML>=6.0.12",
    ]
    assert pyproject["project"]["optional-dependencies"]["playwright"] == [
        "scrapy-playwright>=0.0.48,<0.1"
    ]
    assert pyproject["project"]["scripts"] == {"scraper": "scraper.cli:main"}


def test_git_index_secret_scan_catches_staged_only_secret(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    (repo / "safe.py").write_text("print('ok')\n", encoding="utf-8")
    subprocess.run(["git", "add", "safe.py"], cwd=repo, check=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=repo,
        check=True,
        capture_output=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        },
    )
    staged_key = "tok" + "en"
    staged_value = "1234567890123"
    (repo / "new_config.py").write_text(
        f'{staged_key} = "{staged_value}"\n', encoding="utf-8"
    )
    subprocess.run(["git", "add", "new_config.py"], cwd=repo, check=True)
    staged = dict(_git_index_source_blobs(repo))
    assert SECRET_ASSIGNMENT.search(staged["new_config.py"])


def _source_files(paths: list[str]) -> list[str]:
    return [
        path
        for path in paths
        if Path(path).suffix in {".py", ".toml", ".yml", ".yaml", ".ini", ".json"}
        and not path.startswith("README")
    ]


def _git_index_source_blobs(repo: Path) -> list[tuple[str, str]]:
    index = subprocess.run(
        ["git", "ls-files", "-s", "-z"],
        cwd=repo,
        capture_output=True,
        check=True,
    ).stdout
    blobs: list[tuple[str, str]] = []
    for record in index.split(b"\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\t", 1)
        blob_hash = metadata.split()[1].decode("ascii")
        relpath = raw_path.decode("utf-8", errors="surrogateescape")
        if relpath not in _source_files([relpath]):
            continue
        blob = subprocess.run(
            ["git", "cat-file", "blob", blob_hash],
            cwd=repo,
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8", errors="ignore")
        blobs.append((relpath, blob))
    return blobs
