import json
import threading
import urllib.error
import urllib.request
import unittest
from http.server import ThreadingHTTPServer

from pil_link import server


class PILLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.SESSION_TOKEN = "test-token"
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        with server.EVENT_LOCK:
            server.EVENTS.clear()
            server.NEXT_EVENT_ID = 1

    def request(self, path, method="GET", payload=None, token="test-token"):
        url = self.base + path
        if token is not None:
            url += ("&" if "?" in url else "?") + "token=" + token
        body = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=body, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=2) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_health_is_available(self):
        status, body = self.request("/health", token=None)
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")

    def test_event_can_be_sent_and_received_by_target(self):
        status, body = self.request(
            "/api/events", "POST",
            {"source": "laptop", "target": "phone", "message": "hello"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["event"]["message"], "hello")
        status, received = self.request("/api/events?target=phone&after=0")
        self.assertEqual(status, 200)
        self.assertEqual(len(received["events"]), 1)
        self.assertEqual(received["events"][0]["source"], "laptop")

    def test_events_are_not_delivered_to_wrong_target(self):
        self.request("/api/events", "POST",
                     {"source": "phone", "target": "laptop", "message": "ping"})
        _, received = self.request("/api/events?target=phone&after=0")
        self.assertEqual(received["events"], [])

    def test_after_cursor_prevents_duplicate_delivery(self):
        self.request("/api/events", "POST",
                     {"source": "laptop", "target": "phone", "message": "one"})
        self.request("/api/events", "POST",
                     {"source": "laptop", "target": "phone", "message": "two"})
        _, received = self.request("/api/events?target=phone&after=1")
        self.assertEqual([event["message"] for event in received["events"]], ["two"])

    def test_rejects_missing_token(self):
        status, body = self.request("/api/events?target=phone&after=0", token=None)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "unauthorized")

    def test_rejects_same_source_and_target(self):
        status, body = self.request(
            "/api/events", "POST",
            {"source": "phone", "target": "phone", "message": "invalid"}
        )
        self.assertEqual(status, 400)

    def test_rejects_invalid_device(self):
        status, body = self.request(
            "/api/events", "POST",
            {"source": "tablet", "target": "phone", "message": "invalid"}
        )
        self.assertEqual(status, 400)

    def test_rejects_non_text_message(self):
        status, body = self.request(
            "/api/events", "POST",
            {"source": "phone", "target": "laptop", "message": 123}
        )
        self.assertEqual(status, 400)

    def test_message_is_trimmed_and_limited(self):
        long_message = "x" * 200
        _, body = self.request(
            "/api/events", "POST",
            {"source": "phone", "target": "laptop", "message": "  " + long_message + "  "}
        )
        self.assertEqual(len(body["event"]["message"]), 160)

    def test_events_are_kept_in_bounded_memory(self):
        for index in range(server.MAX_EVENTS + 5):
            server.add_event("laptop", "phone", str(index))
        with server.EVENT_LOCK:
            self.assertEqual(len(server.EVENTS), server.MAX_EVENTS)
            self.assertEqual(server.EVENTS[0]["message"], "5")


if __name__ == "__main__":
    unittest.main()
