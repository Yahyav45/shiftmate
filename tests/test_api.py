"""End-to-end API tests against a real (ephemeral-port) HTTP server."""

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from app.db import connect
from app.server import make_handler


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = connect(":memory:")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.conn))
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.conn.close()

    def request(self, method, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as response:
                body = response.read().decode()
                return response.status, json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode())

    def test_health(self):
        status, body = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")

    def test_shift_lifecycle_and_errors(self):
        status, shift = self.request(
            "POST", "/api/shifts", {"date": "2027-03-01", "shift_type": "night"}
        )
        self.assertEqual(status, 201)

        status, fetched = self.request("GET", f"/api/shifts/{shift['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["shift_type"], "night")

        status, _ = self.request("DELETE", f"/api/shifts/{shift['id']}")
        self.assertEqual(status, 200)

        status, body = self.request("GET", f"/api/shifts/{shift['id']}")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_validation_error_is_400(self):
        status, body = self.request(
            "POST", "/api/shifts", {"date": "not-a-date", "shift_type": "night"}
        )
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_unknown_route_is_404(self):
        status, _ = self.request("GET", "/api/nope")
        self.assertEqual(status, 404)

    def test_rotation_and_stats(self):
        status, body = self.request(
            "POST", "/api/rotation/generate",
            {"pattern": "2M-2N-2Off", "start_date": "2027-04-01", "weeks": 1},
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["created"], 7)

        status, stats = self.request("GET", "/api/stats")
        self.assertEqual(status, 200)
        self.assertIn("counts_by_type", stats)
        self.assertIn("sleep_last_7_days", stats)


if __name__ == "__main__":
    unittest.main()
