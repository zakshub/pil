#!/usr/bin/env python3
"""Exchange PIL Link events and trigger Android vibration through Termux:API.

Run this in the native Termux app, not inside a Debian PRoot.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import threading
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def fetch_events(server: str, token: str, after: int, timeout: float = 5.0) -> list[dict]:
    query = urlencode({"target": "phone", "after": after, "token": token})
    request = Request(
        f"{server.rstrip('/')}/api/events?{query}",
        headers={"Cache-Control": "no-store"},
    )
    with urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("events", [])


def send_event(server: str, token: str, message: str, timeout: float = 5.0) -> dict:
    query = urlencode({"token": token})
    payload = json.dumps({
        "source": "phone",
        "target": "laptop",
        "message": message.strip()[:160] or "Phone test event",
    }).encode("utf-8")
    request = Request(
        f"{server.rstrip('/')}/api/events?{query}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result["event"]


def vibrate(duration_ms: int) -> None:
    subprocess.run(
        ["termux-vibrate", "-d", str(duration_ms)],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def receive_loop(server: str, token: str, interval: float, duration: int, stop: threading.Event) -> None:
    cursor = 0
    try:
        existing = fetch_events(server, token, cursor)
        if existing:
            cursor = max(int(event["id"]) for event in existing)
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        print(f"Initial receive connection failed: {error}", file=sys.stderr)
        stop.set()
        return

    while not stop.is_set():
        try:
            events = fetch_events(server, token, cursor)
            for event in events:
                event_id = int(event["id"])
                if event_id <= cursor:
                    continue
                cursor = event_id
                print(f"\nEvent from {event.get('source', 'device')}: {event.get('message', '')}")
                try:
                    vibrate(duration)
                    print("Android vibration command completed.")
                except (OSError, subprocess.CalledProcessError) as error:
                    print(f"Android vibration failed: {error}", file=sys.stderr)
        except (URLError, TimeoutError, ValueError, KeyError) as error:
            print(f"Receive connection error: {error}", file=sys.stderr)
        stop.wait(interval)


def main() -> int:
    parser = argparse.ArgumentParser(description="Send and receive PIL Link events from Android.")
    parser.add_argument("--server", required=True, help="Laptop server base URL, for example http://192.168.1.33:8766")
    parser.add_argument("--token", required=True, help="Session token printed by the laptop server")
    parser.add_argument("--interval", type=float, default=0.8, help="Receive polling interval in seconds")
    parser.add_argument("--duration", type=int, default=300, help="Vibration duration in milliseconds")
    args = parser.parse_args()

    if args.interval < 0.2 or args.duration < 50:
        parser.error("interval must be at least 0.2 seconds and duration at least 50 milliseconds")
    if shutil.which("termux-vibrate") is None:
        print("termux-vibrate was not found. Install the Termux:API app and run: pkg install termux-api", file=sys.stderr)
        return 2

    try:
        # Validate the session before starting the interactive client.
        fetch_events(args.server, args.token, 0)
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        print(f"Initial connection failed: {error}", file=sys.stderr)
        return 1

    stop = threading.Event()
    receiver = threading.Thread(
        target=receive_loop,
        args=(args.server, args.token, args.interval, args.duration, stop),
        daemon=True,
    )
    receiver.start()

    print("PIL Link two-way Android client is running.")
    print("Incoming laptop events trigger vibration.")
    print("Type a message and press Enter to send it to the laptop.")
    print("Press Ctrl+C to stop.")
    try:
        while not stop.is_set():
            try:
                message = input("Send to laptop > ").strip()
            except EOFError:
                break
            if not message:
                continue
            try:
                event = send_event(args.server, args.token, message)
                print(f"Sent event #{event['id']} to laptop.")
            except (URLError, TimeoutError, ValueError, KeyError) as error:
                print(f"Send failed: {error}", file=sys.stderr)
    finally:
        stop.set()
        receiver.join(timeout=2)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nPIL Link Android client stopped.")
