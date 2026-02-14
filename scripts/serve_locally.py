#!/usr/bin/env python3

import argparse
import http.server
import logging
import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR: Path = Path(__file__).resolve().parent.parent

logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class Args:
    html_dir: Path
    host: str
    port: int
    verbosity: int


def parse_args() -> Args:
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--html",
        type=Path,
        default=PROJECT_DIR / "docs" / "build" / "html",
        metavar="HTML_DIR",
        help="Directory containing HTML files to serve.",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="localhost",
        metavar="HOST",
        help="Web server host to listen on.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=9000,
        metavar="PORT",
        help="Web server port to listen on.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        dest="verbosity",
        help="Increase logging verbosity (0-2).",
    )
    args = parser.parse_args()
    return Args(
        html_dir=args.html.resolve(),
        host=args.host,
        port=args.port,
        verbosity=args.verbosity,
    )


def main() -> None:
    args = parse_args()

    log_level: int
    if args.verbosity == 0:
        log_level = logging.ERROR
    elif args.verbosity == 1:
        log_level = logging.INFO
    else:
        log_level = logging.DEBUG
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    if not args.html_dir.is_dir():
        raise FileNotFoundError(f"HTML directory not found: {args.html_dir}")

    os.chdir(args.html_dir)
    httpd = http.server.HTTPServer(
        (args.host, args.port),
        http.server.SimpleHTTPRequestHandler,
    )
    url = "http://" + ":".join(map(str, httpd.server_address))
    logger.info("Starting HTTP server on %s", url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down HTTP server")
        httpd.shutdown()
    finally:
        logger.info("Closing HTTP server")
        httpd.server_close()


if __name__ == "__main__":
    main()
