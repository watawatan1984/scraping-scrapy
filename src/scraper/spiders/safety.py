from __future__ import annotations

from urllib.parse import urljoin, urlsplit


def allowed_origins(start_urls: list[str]) -> set[tuple[str, str]]:
    origins: set[tuple[str, str]] = set()
    for start_url in start_urls:
        parsed = urlsplit(start_url)
        if parsed.scheme and parsed.netloc:
            origins.add((parsed.scheme.lower(), parsed.netloc.lower()))
    return origins


def allowed_domains(start_urls: list[str]) -> list[str]:
    domains: list[str] = []
    for start_url in start_urls:
        hostname = urlsplit(start_url).hostname
        if hostname and hostname not in domains:
            domains.append(hostname)
    return domains


def is_same_origin_url(url: str, base_url: str, origins: set[tuple[str, str]]) -> bool:
    parsed = urlsplit(urljoin(base_url, url))
    return (parsed.scheme.lower(), parsed.netloc.lower()) in origins
