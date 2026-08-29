from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from types import TracebackType


class DemoSiteServer:
    def __init__(self, root: Path, host: str = "127.0.0.1", port: int = 8767) -> None:
        self.root = root
        self.host = host
        self.port = port
        handler = partial(SimpleHTTPRequestHandler, directory=str(root))
        self.httpd = ThreadingHTTPServer((host, port), handler)
        self.thread = Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def __enter__(self) -> DemoSiteServer:
        self.thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)
