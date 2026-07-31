from __future__ import annotations

import threading
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from visual_poor_exam_server import Handler as BaseHandler, LOCK, STATE, _available


UI_ROOT = Path(__file__).resolve().parent / "visual_exam_ui_v2"
PRESENTATION_SECONDS = 20


class Handler(BaseHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_ROOT), **kwargs)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/api/status":
            with LOCK:
                payload = dict(STATE)
            payload["minimum_presentation_seconds"] = PRESENTATION_SECONDS
            self._json(payload)
            return
        return super().do_GET()


def serve() -> None:
    port = next(port for port in range(8765, 8780) if _available(port))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Visual poor-skill examiner: {url}")
    threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
