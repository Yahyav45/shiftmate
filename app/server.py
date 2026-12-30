"""HTTP layer: a small REST JSON API + static dashboard.

Built on ``http.server.ThreadingHTTPServer`` so ShiftMate runs anywhere
Python 3 does, with zero pip installs. Routing is explicit and tiny;
all business logic lives in :mod:`app.services`.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import services
from .db import connect
from .exports import shifts_to_csv, shifts_to_ics
from .validation import ValidationError

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
MAX_BODY_BYTES = 64 * 1024


def make_handler(conn):
    """Build a request-handler class bound to one DB connection."""

    class ShiftMateHandler(BaseHTTPRequestHandler):
        server_version = "ShiftMate/1.0"

        # ------------------------------------------------------ helpers
        def log_message(self, fmt, *args):  # keep test/CLI output clean
            if os.environ.get("SHIFTMATE_DEBUG"):
                super().log_message(fmt, *args)

        def _send(self, status, body, content_type="application/json"):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status, message):
            self._send(status, {"error": message})

        def _read_json(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY_BYTES:
                raise ValidationError("request body too large")
            raw = self.rfile.read(length) if length else b""
            if not raw:
                return {}
            try:
                return json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise ValidationError("request body must be valid JSON")

        def _serve_static(self, filename):
            # Prevent path traversal: only plain filenames from STATIC_DIR.
            safe = os.path.basename(filename)
            path = os.path.join(STATIC_DIR, safe)
            if not os.path.isfile(path):
                return self._send_error(404, "not found")
            content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
            with open(path, "rb") as handle:
                self._send(200, handle.read(), content_type + "; charset=utf-8")

        # ------------------------------------------------------ routing
        def do_GET(self):
            parsed = urlparse(self.path)
            path, query = parsed.path.rstrip("/") or "/", parse_qs(parsed.query)
            try:
                if path == "/":
                    return self._serve_static("index.html")
                if path.startswith("/static/"):
                    return self._serve_static(path[len("/static/"):])
                if path == "/api/health":
                    return self._send(200, {"status": "ok", "service": "shiftmate"})
                if path == "/api/shifts":
                    shifts = services.list_shifts(
                        conn,
                        month=_first(query, "month"),
                        date_from=_first(query, "from"),
                        date_to=_first(query, "to"),
                    )
                    return self._send(200, {"shifts": shifts})
                match = re.fullmatch(r"/api/shifts/(\d+)", path)
                if match:
                    shift = services.get_shift(conn, int(match.group(1)))
                    if shift is None:
                        return self._send_error(404, "shift not found")
                    return self._send(200, shift)
                if path == "/api/sleep":
                    return self._send(200, {"sleep_logs": services.list_sleep_logs(conn)})
                if path == "/api/stats":
                    return self._send(200, services.dashboard_stats(conn))
                if path == "/api/export/ics":
                    body = shifts_to_ics(services.list_shifts(conn))
                    return self._download(body, "shiftmate.ics", "text/calendar")
                if path == "/api/export/csv":
                    body = shifts_to_csv(services.list_shifts(conn))
                    return self._download(body, "shiftmate.csv", "text/csv")
                return self._send_error(404, "not found")
            except ValidationError as exc:
                return self._send_error(400, str(exc))
            except Exception:  # pragma: no cover - defensive
                return self._send_error(500, "internal server error")

        def do_POST(self):
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                payload = self._read_json()
                if path == "/api/shifts":
                    return self._send(201, services.create_shift(conn, payload))
                if path == "/api/rotation/generate":
                    shifts = services.generate_and_store_rotation(conn, payload)
                    return self._send(201, {"created": len(shifts), "shifts": shifts})
                if path == "/api/sleep":
                    return self._send(201, services.create_sleep_log(conn, payload))
                return self._send_error(404, "not found")
            except ValidationError as exc:
                return self._send_error(400, str(exc))
            except Exception:  # pragma: no cover - defensive
                return self._send_error(500, "internal server error")

        def do_PUT(self):
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                match = re.fullmatch(r"/api/shifts/(\d+)", path)
                if not match:
                    return self._send_error(404, "not found")
                updated = services.update_shift(
                    conn, int(match.group(1)), self._read_json()
                )
                if updated is None:
                    return self._send_error(404, "shift not found")
                return self._send(200, updated)
            except ValidationError as exc:
                return self._send_error(400, str(exc))
            except Exception:  # pragma: no cover - defensive
                return self._send_error(500, "internal server error")

        def do_DELETE(self):
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                match = re.fullmatch(r"/api/shifts/(\d+)", path)
                if match:
                    if services.delete_shift(conn, int(match.group(1))):
                        return self._send(200, {"deleted": True})
                    return self._send_error(404, "shift not found")
                match = re.fullmatch(r"/api/sleep/(\d+)", path)
                if match:
                    if services.delete_sleep_log(conn, int(match.group(1))):
                        return self._send(200, {"deleted": True})
                    return self._send_error(404, "sleep log not found")
                return self._send_error(404, "not found")
            except Exception:  # pragma: no cover - defensive
                return self._send_error(500, "internal server error")

        def _download(self, body, filename, content_type):
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header(
                "Content-Disposition", f'attachment; filename="{filename}"'
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return ShiftMateHandler


def _first(query, key):
    values = query.get(key)
    return values[0] if values else None


def run(host="127.0.0.1", port=8000, db_path=None, seed=False):
    """Start the server (blocking). Returns the server instance on Ctrl+C."""
    conn = connect(db_path) if db_path else connect()
    if seed:
        from .seed import seed_demo_data

        result = seed_demo_data(conn)
        print(f"Seed: {result}", flush=True)
    server = ThreadingHTTPServer((host, port), make_handler(conn))
    print(f"ShiftMate running at http://{host}:{port}  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
        conn.close()
    return server
