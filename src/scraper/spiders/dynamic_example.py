from __future__ import annotations

from scraper.spiders.http_spider import DemoHttpSpider


class DynamicExampleSpider(DemoHttpSpider):
    """Optional scrapy-playwright bridge for JavaScript-rendered pages.

    This spider is not the default and does not bypass authentication, CAPTCHA,
    WAF, robots.txt, rate limits, or other access controls.
    """

    name = "demo_dynamic"

    def start_requests(self):  # type: ignore[no-untyped-def]
        for request in super().start_requests():
            request.meta["playwright"] = True
            yield request
