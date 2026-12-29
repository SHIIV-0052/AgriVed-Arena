#!/usr/bin/env python3
"""AgriVed development/production entry point.

Examples
--------
    python run.py                     # http://0.0.0.0:8000
    python run.py --port 8080 --reload
"""

from __future__ import annotations

import argparse
import os

import uvicorn

from backend.config import HOST, PORT


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the AgriVed server.")
    parser.add_argument("--host", default=HOST, help="Bind address (default: %(default)s)")
    parser.add_argument("--port", type=int, default=PORT, help="Port (default: %(default)s)")
    parser.add_argument("--reload", action="store_true", help="Auto-reload on code changes")
    parser.add_argument(
        "--workers", type=int, default=1, help="Worker processes (ignored with --reload)"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.reload:
        os.environ["AGRIVED_RELOAD"] = "1"
        uvicorn.run(
            "backend.app:app",
            host=args.host,
            port=args.port,
            reload=True,
            log_level="info",
        )
        return

    uvicorn.run(
        "backend.app:app",
        host=args.host,
        port=args.port,
        workers=max(1, args.workers),
        log_level="info",
    )


if __name__ == "__main__":
    main()
