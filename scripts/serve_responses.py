#!/usr/bin/env python3
"""Tiny HTTP server that serves generated proposal content from the responses directory.

The fill bookmarklet extracts the job ID from the URL and fetches
http://localhost:8787/{jobId}.json to get the cover letter and question answers.

Usage:
    serve-responses              # start server (foreground)
    serve-responses &            # start server (background)
    serve-responses --check      # check if server is running

The server serves files from <base_dir>/jobs/responses/ (configured in config.yaml)
"""

import http.server
import json
import sys
import urllib.request
from pathlib import Path

from config_loader import load_config, get_responses_dir
config = load_config()
PORT = config.get("port", 52839)
RESPONSES_DIR = get_responses_dir()


class CORSHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler with CORS headers so bookmarklets can fetch from localhost."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RESPONSES_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        # Quieter logging
        if "favicon" not in str(args):
            super().log_message(format, *args)


def check_running():
    """Check if the server is already running."""
    try:
        urllib.request.urlopen(f"http://localhost:{PORT}/", timeout=1)
        print(f"Server is running on http://localhost:{PORT}/")
        return True
    except Exception:
        print(f"Server is NOT running on port {PORT}")
        return False


def main():
    if "--check" in sys.argv:
        sys.exit(0 if check_running() else 1)

    # Ensure responses directory exists
    RESPONSES_DIR.mkdir(parents=True, exist_ok=True)

    # Write a test file if empty
    test_file = RESPONSES_DIR / "test.json"
    if not test_file.exists():
        test_file.write_text(json.dumps({"status": "server running"}))

    server = http.server.HTTPServer(("0.0.0.0", PORT), CORSHandler)
    print(f"Serving responses from {RESPONSES_DIR}")
    print(f"URL: http://localhost:{PORT}/")
    print(f"Fill bookmarklet will fetch: http://localhost:{PORT}/{{jobId}}.json")
    print("Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()
