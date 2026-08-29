from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urljoin

from parsel import Selector, SelectorList
from scrapy.http import Response

from scraper.models import FieldSpec


def extract_value(
    response: Response | Selector, field: FieldSpec, base_url: str | None = None
) -> str | None:
    selectors = _select(response, field)
    values = [_normalize_piece(value) for value in _selector_values(selectors, field)]
    values = [value for value in values if value]
    if not values:
        return field.default or None
    value = field.join_with.join(values) if field.multiple else values[0]
    if field.kind == "url" or field.attr in {"href", "src"} or _selector_targets_url(field):
        return urljoin(base_url or _base_url(response), value)
    return value


def normalize_row(raw: dict[str, str | None]) -> dict[str, str]:
    return {key: _normalize_piece(value or "") for key, value in raw.items()}


def _select(response: Response | Selector, field: FieldSpec) -> SelectorList[Selector]:
    if field.css:
        return response.css(field.css)
    if field.xpath:
        return response.xpath(field.xpath)
    raise ValueError(f"field {field.name!r} must define css or xpath")


def _selector_values(selectors: SelectorList[Selector], field: FieldSpec) -> Iterable[str]:
    if field.attr:
        return (
            selectors.attrib.get(field.attr, "")
            if len(selectors) == 1
            else selectors.xpath(f"@{field.attr}").getall()
        )
    values = selectors.getall() if field.multiple else [selectors.get(default="")]
    return [value for value in values if value is not None]


def _normalize_piece(value: str) -> str:
    return " ".join(value.split())


def _base_url(response: Response | Selector) -> str:
    return getattr(response, "url", "")


def _selector_targets_url(field: FieldSpec) -> bool:
    selector = field.css or field.xpath or ""
    return (
        "::attr(href)" in selector
        or "::attr(src)" in selector
        or "/@href" in selector
        or "/@src" in selector
    )
