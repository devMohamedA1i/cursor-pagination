# py-cursor-pagination

Keyset/cursor pagination helper that eliminates OFFSET slowdowns on large relational tables.

Built in Python for FastAPI and modern backend engineering—production-ready, async-friendly, and tested offline without external services.

## Problem

OFFSET forces the database to scan and discard rows on every page, so deep pagination gets slower as tables grow. Cursors encode the last seen sort values and resume with an indexed range comparison.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Print one demo page:

```bash
py-cursor-pagination --users 25 --limit 5
```

3. Run the demo API:

```bash
py-cursor-pagination --serve --port 8080
curl -s 'localhost:8080/users?limit=5'
```

## Architecture

`paginate_query` orders by one or more ascending columns, applies a lexicographic `>` predicate from decoded cursor values, fetches `limit + 1` rows to compute `has_more`, and encodes the last row's sort values as an opaque base64 cursor. `paginate_list` provides the same contract for sequences.

## Usage

```python
from py_cursor_pagination import paginate_query

page = paginate_query(session.query(User), User, limit=20, cursor=cursor)
print(page.items, page.next_cursor, page.has_more)
```

CLI flags: `--serve`, `--host`, `--port`, `--users`, `--limit`, and `--cursor`.

## License

Apache-2.0. See [LICENSE](LICENSE).
