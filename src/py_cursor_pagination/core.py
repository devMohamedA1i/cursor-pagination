"""Keyset cursor pagination for SQLAlchemy and plain sequences."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass

from sqlalchemy import and_, or_, tuple_


@dataclass(frozen=True, slots=True)
class Page:
    items: list
    next_cursor: str | None
    has_more: bool

    def to_dict(self, serialize=lambda x: x):
        return {
            "items": [serialize(i) for i in self.items],
            "next_cursor": self.next_cursor,
            "has_more": self.has_more,
        }


def encode_cursor(values):
    raw = json.dumps(list(values), separators=(",", ":"), default=str).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor):
    if not cursor:
        raise ValueError("cursor is required")
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except Exception as exc:
        raise ValueError("invalid cursor") from exc
    if not isinstance(data, list) or not data:
        raise ValueError("invalid cursor")
    return data


def _validate_limit(limit):
    if limit < 1 or limit > 1000:
        raise ValueError("limit must be between 1 and 1000")
    return int(limit)


def paginate_list(items, limit=20, cursor=None, key=None):
    _validate_limit(limit)
    key = key or (lambda item: item["id"] if isinstance(item, dict) else item.id)
    ordered = sorted(items, key=key)
    if cursor:
        values = decode_cursor(cursor)
        if len(values) != 1:
            raise ValueError("cursor must contain exactly one value")
        start_value = values[0]
        ordered = [item for item in ordered if _greater(key(item), start_value)]
    page_items = ordered[:limit]
    has_more = len(ordered) > limit
    next_cursor = encode_cursor([key(page_items[-1])]) if has_more and page_items else None
    return Page(page_items, next_cursor, has_more)


def _greater(value, cursor_value):
    try:
        return value > cursor_value
    except TypeError:
        return str(value) > str(cursor_value)


def paginate_query(query, model, limit=20, cursor=None, sort_columns=None):
    _validate_limit(limit)
    sort_columns = list(sort_columns or [model.id])
    for column in sort_columns:
        query = query.order_by(column.asc())
    if cursor:
        values = decode_cursor(cursor)
        if len(values) != len(sort_columns):
            raise ValueError("cursor does not match sort columns")
        if len(sort_columns) == 1:
            query = query.where(sort_columns[0] > values[0])
        elif len(sort_columns) == 2:
            query = query.where(tuple_(*sort_columns) > tuple_(*values))
        else:
            conditions = []
            for index, column in enumerate(sort_columns):
                clauses = [sort_columns[j] == values[j] for j in range(index)]
                clauses.append(column > values[index])
                conditions.append(and_(*clauses))
            query = query.where(or_(*conditions))
    rows = query.limit(int(limit) + 1).all()
    has_more = len(rows) > int(limit)
    page_items = rows[: int(limit)]
    next_cursor = None
    if has_more and page_items:
        last = page_items[-1]
        next_cursor = encode_cursor([getattr(last, column.key) for column in sort_columns])
    return Page(list(page_items), next_cursor, has_more)
