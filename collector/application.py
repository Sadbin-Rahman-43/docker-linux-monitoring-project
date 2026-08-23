#!/usr/bin/env python3
"""Dependency-free metrics collector HTTP service."""

import json
import os
import platform
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "0.0.0.0"
PORT = 6000
DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
STATE_FILE = DATA_DIR / "status.json"


def collect_metrics():
    """Collect portable host/container metrics without third-party packages."""
    load_average = os.getloadavg() if hasattr(os, "getloadavg") else (0.0, 0.0, 0.0)
    return {
        "service": "metrics-collector",
        "status": "ok",
        "hostname": platform.node(),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "process_id": os.getpid(),
        "load_average": {
            "1m": round(load_average[0], 3),
            "5m": round(load_average[1], 3),
            "15m": round(load_average[2], 3),
        },
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def save_state(metrics):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")


class MetricsHandler(BaseHTTPRequestHandler):
    def send_json(self, payload, status_code=200):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - required by BaseHTTPRequestHandler
        if self.path == "/status":
            metrics = collect_metrics()
            save_state(metrics)
            self.send_json(metrics)
        elif self.path == "/metrics":
            metrics = collect_metrics()
            save_state(metrics)
            self.send_json({"metrics": metrics})
        elif self.path == "/health":
            self.send_json({"status": "healthy", "service": "metrics-collector"})
        else:
            self.send_json(
                {
                    "error": "not_found",
                    "available_endpoints": ["/status", "/metrics", "/health"],
                },
                status_code=404,
            )

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}", flush=True)


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Metrics collector listening on {HOST}:{PORT}", flush=True)
    server = ThreadingHTTPServer((HOST, PORT), MetricsHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("Metrics collector stopped", flush=True)
