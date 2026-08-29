from __future__ import annotations

from pathlib import Path

import pytest

from tests.helpers.demo_site_server import DemoSiteServer


@pytest.fixture
def demo_site_url() -> str:
    root = Path("tests/fixtures/demo_site").resolve()
    with DemoSiteServer(root) as server:
        yield server.url
