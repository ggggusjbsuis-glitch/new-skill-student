from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
UI_ROOT = ROOT / "visual_exam_ui"
MIN_PRESENTATION_SECONDS = 10
LOCK = threading.Lock()
STATE: dict = {"status": "idle", "started_at": None, "finished_at": None, "summary": None, "error": None}


def _run_suite() -> None:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_root = ROOT / "runs" / f"visual_poor_exam_{stamp}"
    command = [
        sys.executable,
        str(ROOT / "run_candidate_black_box_suite.py"),
        "--run-root",
        str(run_root),
        "--",
        sys.executable,
        str(ROOT / "poor_skill.py"),
    ]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    summary_path = run_root / "suite_report" / "suite_summary.json"
    with LOCK:
        STATE["finished_at"] = time.time()
        STATE["returncode"] = completed.returncode
        if summary_path.is_file():
            STATE["summary"] = json.loads(summary_path.read_text(encoding="utf-8"))
            STATE["status"] = "completed"
        else:
            STATE["status"] = "failed"
            STATE["error"] = "异常 Skill 评测未生成套件汇总文件。"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_ROOT), **kwargs)

    def log_message(self, format: str, *args) -> None:
        return

    def _json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/api/status":
            with LOCK:
                payload = dict(STATE)
            payload["minimum_presentation_seconds"] = MIN_PRESENTATION_SECONDS
            self._json(payload)
            return
        return super().do_GET()

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/start":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        with LOCK:
            if STATE["status"] == "running":
                self._json({"accepted": False, "status": "running"}, HTTPStatus.CONFLICT)
                return
            STATE.update({"status": "running", "started_at": time.time(), "finished_at": None, "summary": None, "error": None})
        threading.Thread(target=_run_suite, daemon=True).start()
        self._json({"accepted": True, "status": "running"})


def _available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        return probe.connect_ex(("127.0.0.1", port)) != 0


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
