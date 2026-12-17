#!/usr/bin/env python3
"""Receive PIL Link events and trigger Android vibration through Termux:API.

Run this in the native Termux app, not inside a Debian PRoot.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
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


def vibrate(duration_ms: int) -> None:
    subprocess.run(
        ["termux-vibrate", "-d", str(duration_ms)],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Vibrate the phone for incoming PIL Link events.")
    parser.add_argument("--server", required=True, help="Laptop server base URL, for example http://192.168.1.33:8766")
    parser.add_argument("--token", required=True, help="Session token printed by the laptop server")
    parser.add_argument("--interval", type=float, default=0.8, help="Polling interval in seconds")
    parser.add_argument("--duration", type=int, default=300, help="Vibration duration in milliseconds")
    args = parser.parse_args()

    if args.interval < 0.2 or args.duration < 50:
        parser.error("interval must be at least 0.2 seconds and duration at least 50 milliseconds")
    if shutil.which("termux-vibrate") is None:
        print("termux-vibrate was not found. Install the Termux:API app and run: pkg install termux-api", file=sys.stderr)
        return 2

    print("PIL Link Android vibration client is running.")
    print("Keep this Termux session open. Press Ctrl+C to stop.")
    cursor = 0

    # Skip old events so starting the client does not replay the event history.
    try:
        existing = fetch_events(args.server, args.token, cursor)
        if existing:
            cursor = max(int(event["id"]) for event in existing)
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        print(f"Initial connection failed: {error}", file=sys.stderr)
        return 1

    while True:
        try:
            events = fetch_events(args.server, args.token, cursor)
            for event in events:
                event_id = int(event["id"])
                if event_id <= cursor:
                    continue
                cursor = event_id
                print(f"Event from {event.get('source', 'device')}: {event.get('message', '')}")
                try:
                    vibrate(args.duration)
                    print("Android vibration command completed.")
                except (OSError, subprocess.CalledProcessError) as error:
                    print(f"Android vibration failed: {error}", file=sys.stderr)
        except (URLError, TimeoutError, ValueError, KeyError) as error:
            print(f"Connection error: {error}", file=sys.stderr)
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nPIL Link Android vibration client stopped.")
