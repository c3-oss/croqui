#!/usr/bin/env python3
"""Serve the work's folder on this machine and open one of its players."""
import argparse
import errno
import mimetypes
import re
import sys
import unicodedata
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
PAGES = {
    "player": ROOT / "build/player",
    "apartments": ROOT / "apartments",
    "viewer": ROOT / "build/site/viewer",
    "viewer-old": ROOT / "build/site/viewer-old",
}
TYPES = {".js": "text/javascript", ".json": "application/json", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".wasm": "application/wasm"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    root = ROOT
    home = "player"

    def find(self, url):
        """Pages come from this folder, sound and scores from the root."""
        path = unquote(urlsplit(url).path)
        for form in ("NFC", "NFD"):
            parts = [p for p in unicodedata.normalize(form, path).split("/") if p]
            if any(p.startswith(".") for p in parts):
                return None
            base = self.root
            if parts and parts[0] in PAGES:
                base, parts = PAGES[parts[0]], parts[1:] or ["index.html"]
            try:
                file = base.joinpath(*parts)
                if file.is_file():
                    return file
            except (OSError, ValueError):
                return None
        return None

    def span(self, size):
        """First and last byte asked for, or None for the whole file."""
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        if not match or match.group(1) == match.group(2) == "":
            return None
        first, last = match.groups()
        if first == "":
            return max(0, size - int(last)), size - 1
        return int(first), min(int(last), size - 1) if last else size - 1

    def do_GET(self, body=True):
        path = urlsplit(self.path).path
        if path == "/" or path[1:] in PAGES:
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", f"/{path[1:] or self.home}/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        file = self.find(self.path)
        if not file:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        with file.open("rb") as data:
            size = file.stat().st_size
            span = self.span(size)
            if span and (span[0] >= size or span[0] > span[1]):
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            first, last = span or (0, size - 1)
            kind = TYPES.get(file.suffix) or mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            if kind.startswith("text/"):
                kind += "; charset=utf-8"
            self.send_response(HTTPStatus.PARTIAL_CONTENT if span else HTTPStatus.OK)
            self.send_header("Content-Type", kind)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(last - first + 1))
            if span:
                self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
            self.end_headers()
            if not body:
                return
            data.seek(first)
            left = last - first + 1
            while left > 0 and (block := data.read(min(left, 1 << 16))):
                self.wfile.write(block)
                left -= len(block)

    def do_HEAD(self):
        self.do_GET(body=False)

    def handle_one_request(self):
        # Browsers drop audio connections while seeking.
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def log_message(self, *args):
        pass


def bind(port):
    try:
        return ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as error:
        if error.errno not in (errno.EADDRINUSE, errno.EACCES):
            raise
        return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", nargs="?", choices=PAGES, default="player")
    parser.add_argument("--port", type=int, default=8105, help="preferred port (a free one is used if it is busy)")
    parser.add_argument("--root", type=Path, default=ROOT, help="folder that holds audio/ and score/")
    parser.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    Handler.root = args.root.resolve()
    Handler.home = args.page
    ThreadingHTTPServer.daemon_threads = True
    server = bind(args.port)
    url = f"http://127.0.0.1:{server.server_port}/{args.page}/"
    print(f"Große Maschinen at {url}  (Ctrl+C stops it)", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


if __name__ == "__main__":
    sys.exit(main())
