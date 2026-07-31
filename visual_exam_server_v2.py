from __future__ import annotations

import threading
import webbrowser
from http.server import ThreadingHTTPServer

from visual_exam_server import Handler, _available


def serve() -> None:
    port = next(port for port in range(8765, 8780) if _available(port))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Visual examiner: {url}")
    # Browser launch cannot prevent the local server from becoming available.
    threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
