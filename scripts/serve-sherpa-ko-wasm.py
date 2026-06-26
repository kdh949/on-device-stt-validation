#!/usr/bin/env python3
"""Serve sherpa-onnx WASM assets with cross-origin isolation headers."""

from __future__ import annotations

import argparse
import functools
import http.server
import logging
from pathlib import Path


class CrossOriginIsolatedHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler that enables SharedArrayBuffer for pthread WASM."""

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".wasm": "application/wasm",
    }

    def end_headers(self) -> None:
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Cache-Control",
            "no-store, no-cache, must-revalidate, max-age=0",
        )
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=6006)
    parser.add_argument("--directory", required=True)
    return parser.parse_args()


def main() -> None:
    """Start the local static server."""
    args = parse_args()
    directory = Path(args.directory).resolve()
    handler = functools.partial(
        CrossOriginIsolatedHandler,
        directory=str(directory),
    )

    httpd = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.info("Serving sherpa-onnx Korean WASM demo")
    logging.info("URL: http://%s:%d/", args.host, args.port)
    logging.info("Directory: %s", directory)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
