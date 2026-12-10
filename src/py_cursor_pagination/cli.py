"""CLI for py-cursor-pagination."""

from __future__ import annotations

import argparse
import json

import uvicorn

from . import __version__
from .app import User, create_app, make_session
from .core import paginate_query


def build_parser():
    p = argparse.ArgumentParser(
        prog="py-cursor-pagination",
        description="Demo keyset pagination without OFFSET.",
    )
    p.add_argument(
        "--serve", action="store_true", help="run the demo API instead of printing one page"
    )
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--users", type=int, default=25)
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--cursor")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    session = make_session(args.users)
    if args.serve:
        uvicorn.run(create_app(session), host=args.host, port=args.port)
        return 0
    page = paginate_query(session.query(User), User, limit=args.limit, cursor=args.cursor)
    print(
        json.dumps(
            {
                "items": [{"id": u.id, "name": u.name} for u in page.items],
                "next_cursor": page.next_cursor,
                "has_more": page.has_more,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
