#!/usr/bin/env python3
"""PIL Link: a small, local-only event relay for a laptop and Android phone."""

from __future__ import annotations

import argparse
import json
import secrets
import socket
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
MAX_BODY_BYTES = 8_192
MAX_EVENTS = 500
EVENTS: deque[dict] = deque(maxlen=MAX_EVENTS)
EVENT_LOCK = threading.Lock()
NEXT_EVENT_ID = 1
SESSION_TOKEN = ""


def local_ip() -> str:
    """Find the preferred LAN address without sending application data."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def add_event(source: str, target: str, message: str) -> dict:
    global NEXT_EVENT_ID
    with EVENT_LOCK:
        event = {
            "id": NEXT_EVENT_ID,
            "source": source,
            "target": target,
            "message": message,
            "created_at": time.time(),
        }
        NEXT_EVENT_ID += 1
        EVENTS.append(event)
        return event


def get_events(target: str, after: int) -> list[dict]:
    with EVENT_LOCK:
        return [event for event in EVENTS if event["target"] == target and event["id"] > after]


class Handler(BaseHTTPRequestHandler):
    server_version = "PILLink/0.1"

    def log_message(self, fmt: str, *args: object) -> None:
        # Do not log request paths because the session token is in the query string.
        print(f"[PIL Link] HTTP request from {self.address_string()}")

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authorized(self) -> bool:
        supplied = parse_qs(urlparse(self.path).query).get("token", [""])[0]
        return secrets.compare_digest(supplied, SESSION_TOKEN)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self.send_json(200, {"status": "ok", "service": "PIL Link", "version": "0.1"})
            return

        if parsed.path == "/":
            query = parse_qs(parsed.query)
            token = query.get("token", [""])[0]
            device = query.get("device", [""])[0]
            if not secrets.compare_digest(token, SESSION_TOKEN) or device not in {"laptop", "phone"}:
                self.send_error(403, "Open the device link printed by the server.")
                return
            page = (WEB_ROOT / "index.html").read_text(encoding="utf-8")
            page = page.replace("__DEVICE__", device).replace("__TOKEN__", SESSION_TOKEN)
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/events":
            if not self.authorized():
                self.send_json(403, {"error": "unauthorized"})
                return
            query = parse_qs(parsed.query)
            target = query.get("target", [""])[0]
            if target not in {"laptop", "phone"}:
                self.send_json(400, {"error": "target must be laptop or phone"})
                return
            try:
                after = max(0, int(query.get("after", ["0"])[0]))
            except ValueError:
                self.send_json(400, {"error": "after must be an integer"})
                return
            self.send_json(200, {"events": get_events(target, after)})
            return

        self.send_error(404, "Not found")

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/events":
            self.send_error(404, "Not found")
            return
        if not self.authorized():
            self.send_json(403, {"error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "invalid content length"})
            return
        if length < 1 or length > MAX_BODY_BYTES:
            self.send_json(413, {"error": "request body must be between 1 and 8192 bytes"})
            return
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "invalid JSON"})
            return

        source = payload.get("source")
        target = payload.get("target")
        message = payload.get("message", "")
        if source not in {"laptop", "phone"} or target not in {"laptop", "phone"}:
            self.send_json(400, {"error": "source and target must be laptop or phone"})
            return
        if source == target:
            self.send_json(400, {"error": "source and target must be different"})
            return
        if not isinstance(message, str):
            self.send_json(400, {"error": "message must be text"})
            return
        message = message.strip()[:160] or "Test event"
        event = add_event(source, target, message)
        self.send_json(201, {"event": event})


def main() -> None:
    global SESSION_TOKEN
    parser = argparse.ArgumentParser(description="Run the PIL Link local device relay.")
    parser.add_argument("--host", default="0.0.0.0", help="Network interface to bind (default: all local interfaces)")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port (default: 8765)")
    args = parser.parse_args()

    SESSION_TOKEN = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    ip = local_ip()
    print("\nPIL Link is running. Keep this terminal open.")
    print(f"Laptop link: http://127.0.0.1:{args.port}/?device=laptop&token={SESSION_TOKEN}")
    print(f"Phone link:  http://{ip}:{args.port}/?device=phone&token={SESSION_TOKEN}")
    print(f"Health:      http://127.0.0.1:{args.port}/health")
    print("Both devices must be on the same trusted WiFi network.")
    print("This server is intended for a trusted local network, not public internet exposure.")
    print("Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping PIL Link...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
