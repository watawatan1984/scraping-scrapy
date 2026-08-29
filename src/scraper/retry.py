from __future__ import annotations

from typing import Any, cast

from scrapy import Spider
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.http import Request, Response
from twisted.internet.defer import Deferred


class RetryBackoffMiddleware(RetryMiddleware):
    def __init__(self, settings: Any) -> None:
        super().__init__(settings)
        self.backoff_base = float(settings.getfloat("RETRY_BACKOFF_BASE", 0.5))

    def process_response(  # type: ignore[override]
        self, request: Request, response: Response, spider: Spider | None = None
    ) -> Deferred[Request] | Response:
        if request.meta.get("dont_retry", False):
            return response
        if response.status in self.retry_http_codes:
            reason = str(response.status)
            retry_request = self._retry(request, reason)
            if retry_request:
                return self._defer_retry(retry_request)
        return response

    def process_exception(  # type: ignore[override]
        self, request: Request, exception: Exception, spider: Spider | None = None
    ) -> Deferred[Request] | None:
        if isinstance(exception, self.exceptions_to_retry) and not request.meta.get(
            "dont_retry", False
        ):
            retry_request = self._retry(request, exception)
            if retry_request:
                return self._defer_retry(retry_request)
        return None

    def _defer_retry(self, request: Request) -> Deferred[Request]:
        from twisted.internet import reactor
        from twisted.internet.task import deferLater

        delay = retry_backoff_delay(
            retry_times=int(request.meta.get("retry_times", 1)),
            base_seconds=self.backoff_base,
        )
        request.meta["retry_backoff_seconds"] = delay
        if delay <= 0:
            deferred: Deferred[Request] = Deferred()
            deferred.callback(request)
            return deferred
        return cast(Deferred[Request], deferLater(reactor, delay, lambda: request))


def retry_backoff_delay(retry_times: int, base_seconds: float) -> float:
    if retry_times <= 0 or base_seconds <= 0:
        return 0.0
    return float(base_seconds * (2 ** (retry_times - 1)))
