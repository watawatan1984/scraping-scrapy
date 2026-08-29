from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, TypeVar, cast

import yaml

from scraper.models import (
    CrawlerSpec,
    FieldSpec,
    LimitsSpec,
    LoggingSpec,
    OutputSpec,
    PaginationSpec,
    RequestSpec,
    ScrapyConfig,
    TargetSpec,
)

LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
DEFAULT_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
PROTECTED_OUTPUT_PARTS = {
    "src",
    "config",
    "examples",
    "expected",
    "fixtures",
    "tests",
}
T = TypeVar("T")


ALLOWED_OUTPUT_ENCODINGS = {"utf-8-sig", "utf-8"}


def load_config(path: Path) -> ScrapyConfig:
    with path.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a mapping")
    return validate_config(cast(dict[str, object], raw), base_dir=_config_base_dir(path))


def validate_config(raw: dict[str, object], base_dir: Path | None = None) -> ScrapyConfig:
    base_dir = (base_dir or Path.cwd()).resolve()
    start_urls = _str_list(raw.get("start_urls"), "start_urls")
    if not start_urls:
        raise ValueError("start_urls must contain at least one URL")

    request_raw = _mapping(raw.get("request"), "request", default={})
    limits_raw = _mapping(raw.get("limits"), "limits", default={})
    extract_raw = _mapping(raw.get("extract"), "extract")
    output_raw = _mapping(raw.get("output"), "output")
    crawler_raw = _mapping(raw.get("crawler"), "crawler", default={})
    logging_raw = _mapping(raw.get("logging"), "logging", default={})

    fields_raw = _sequence(extract_raw.get("fields"), "extract.fields")
    fields = [_field_spec(_mapping(field, "extract.fields[]")) for field in fields_raw]
    if not fields:
        raise ValueError("extract.fields must contain at least one field")

    level = str(logging_raw.get("level", "INFO")).upper()
    if level not in LOG_LEVELS:
        raise ValueError(f"unsupported logging level: {level}")

    pagination_raw = _mapping(crawler_raw.get("pagination"), "crawler.pagination", default={})
    spider = str(crawler_raw.get("spider", "http"))
    if spider not in {"http", "crawl", "dynamic"}:
        raise ValueError("crawler.spider must be one of: http, crawl, dynamic")

    cookies_enabled = _bool(crawler_raw.get("cookies_enabled", False), "crawler.cookies_enabled")

    field_order = _str_list(output_raw.get("field_order"), "output.field_order", default=[])
    if not field_order:
        field_order = [field.name for field in fields]
    output_path = _safe_output_path(_str(output_raw.get("path"), "output.path"), base_dir)
    output_encoding = _str(output_raw.get("encoding", "utf-8-sig"), "output.encoding")
    if output_encoding not in ALLOWED_OUTPUT_ENCODINGS:
        raise ValueError("output.encoding must be one of: utf-8-sig, utf-8")

    return ScrapyConfig(
        start_urls=start_urls,
        request=RequestSpec(
            timeout_seconds=_float(
                request_raw.get("timeout_seconds", 15.0), "request.timeout_seconds"
            ),
            delay_seconds=_float(request_raw.get("delay_seconds", 0.25), "request.delay_seconds"),
            max_retries=_int(request_raw.get("max_retries", 3), "request.max_retries"),
            headers=_env_mapping(request_raw.get("headers", {}), "request.headers"),
            cookies=_env_mapping(request_raw.get("cookies", {}), "request.cookies"),
        ),
        limits=LimitsSpec(
            max_pages=_int(limits_raw.get("max_pages", 3), "limits.max_pages"),
            max_items=_int(limits_raw.get("max_items", 50), "limits.max_items"),
        ),
        extract=TargetSpec(
            row_selector=_str(extract_raw.get("row_selector"), "extract.row_selector"),
            fields=fields,
        ),
        output=OutputSpec(
            path=output_path,
            encoding=output_encoding,
            include_header=_bool(output_raw.get("include_header", True), "output.include_header"),
            field_order=field_order,
            dedupe_keys=_str_list(output_raw.get("dedupe_keys"), "output.dedupe_keys", default=[]),
            allow_empty=_bool(output_raw.get("allow_empty", False), "output.allow_empty"),
        ),
        crawler=CrawlerSpec(
            spider=cast(Any, spider),
            obey_robots_txt=_bool(
                crawler_raw.get("obey_robots_txt", True), "crawler.obey_robots_txt"
            ),
            auto_throttle=_bool(crawler_raw.get("auto_throttle", True), "crawler.auto_throttle"),
            cookies_enabled=cookies_enabled,
            retry_backoff_seconds=_float(
                crawler_raw.get("retry_backoff_seconds", 0.5),
                "crawler.retry_backoff_seconds",
            ),
            user_agent=_str(
                crawler_raw.get("user_agent", "scraping-scrapy-boilerplate/0.1 (+local-demo)"),
                "crawler.user_agent",
            ),
            pagination=PaginationSpec(
                next_css=_optional_str(
                    pagination_raw.get("next_css"), "crawler.pagination.next_css"
                )
            ),
        ),
        logging=LoggingSpec(
            level=level,
            format=_str(logging_raw.get("format", DEFAULT_LOG_FORMAT), "logging.format"),
        ),
    )


def _field_spec(raw: Mapping[str, object]) -> FieldSpec:
    name = _str(raw.get("name"), "field.name")
    css = _optional_str(raw.get("css"), f"field.{name}.css")
    xpath = _optional_str(raw.get("xpath"), f"field.{name}.xpath")
    if not css and not xpath:
        raise ValueError(f"field {name!r} must define css or xpath")
    return FieldSpec(
        name=name,
        css=css,
        xpath=xpath,
        kind=_str(raw.get("kind", "text"), f"field.{name}.kind"),
        attr=_optional_str(raw.get("attr"), f"field.{name}.attr"),
        default=_str(raw.get("default", ""), f"field.{name}.default"),
        required=_bool(raw.get("required", False), f"field.{name}.required"),
        multiple=_bool(raw.get("multiple", False), f"field.{name}.multiple"),
        join_with=_str(raw.get("join_with", " "), f"field.{name}.join_with"),
    )


def _env_mapping(value: object, name: str) -> dict[str, str]:
    raw = _mapping(value, name, default={})
    resolved: dict[str, str] = {}
    for key, item in raw.items():
        key_text = str(key)
        value_text = _str(item, f"{name}.{key_text}")
        if not value_text.startswith("env:"):
            raise ValueError(f"{name}.{key_text} must use an env:VARIABLE_NAME reference")
        env_name = value_text[4:]
        if not env_name:
            raise ValueError(f"{name}.{key_text} has an empty env reference")
        try:
            resolved[key_text] = os.environ[env_name]
        except KeyError as exc:
            raise ValueError(f"missing environment variable: {env_name}") from exc
    return resolved


def _config_base_dir(path: Path) -> Path:
    cursor = path.resolve().parent
    for candidate in (cursor, *cursor.parents):
        if (candidate / ".git").exists():
            return candidate
    return cursor


def _safe_output_path(value: str, base_dir: Path) -> Path:
    path = Path(value)
    if path.suffix.lower() != ".csv":
        raise ValueError("output.path must point to a .csv file")
    resolved = path.resolve() if path.is_absolute() else (base_dir / path).resolve()
    output_root = (base_dir / "output").resolve()
    try:
        resolved.relative_to(output_root)
    except ValueError as exc:
        raise ValueError("output.path must resolve inside the configured output directory") from exc
    return resolved


def _mapping(value: object, name: str, default: T | None = None) -> Mapping[str, object] | T:
    if value is None and default is not None:
        return default
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping")
    return cast(Mapping[str, object], value)


def _sequence(value: object, name: str) -> Sequence[object]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be a list")
    return value


def _str(value: object, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def _optional_str(value: object, name: str) -> str | None:
    if value is None:
        return None
    return _str(value, name)


def _str_list(value: object, name: str, default: list[str] | None = None) -> list[str]:
    if value is None and default is not None:
        return default
    seq = _sequence(value, name)
    if not all(isinstance(item, str) for item in seq):
        raise ValueError(f"{name} must contain only strings")
    return list(cast(Sequence[str], seq))


def _int(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")
    return value


def _float(value: object, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a number")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")
    return float(value)


def _bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")
    return value
