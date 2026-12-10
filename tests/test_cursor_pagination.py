import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from py_cursor_pagination import decode_cursor, encode_cursor, paginate_list, paginate_query
from py_cursor_pagination.app import create_app, make_session
from py_cursor_pagination.cli import build_parser

Base = declarative_base()


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    created_at = Column(Integer, nullable=False)
    name = Column(String, nullable=False)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    db = factory()
    db.add_all(Event(id=i, created_at=i // 2, name=f"e{i}") for i in range(1, 8))
    db.commit()
    yield db
    db.close()


def test_cursor_roundtrip():
    assert decode_cursor(encode_cursor([42])) == [42]
    with pytest.raises(ValueError):
        decode_cursor("not-a-cursor")


def test_paginate_list():
    items = [{"id": i} for i in range(1, 8)]
    first = paginate_list(items, limit=3)
    second = paginate_list(items, limit=3, cursor=first.next_cursor)
    assert [x["id"] for x in first.items] == [1, 2, 3]
    assert [x["id"] for x in second.items] == [4, 5, 6]
    assert second.has_more is True


def test_paginate_query_single_column(session):
    first = paginate_query(session.query(Event), Event, limit=3)
    second = paginate_query(session.query(Event), Event, limit=3, cursor=first.next_cursor)
    assert [e.id for e in first.items] == [1, 2, 3]
    assert [e.id for e in second.items] == [4, 5, 6]


def test_paginate_query_two_columns(session):
    cols = [Event.created_at, Event.id]
    first = paginate_query(session.query(Event), Event, limit=3, sort_columns=cols)
    second = paginate_query(
        session.query(Event), Event, limit=3, cursor=first.next_cursor, sort_columns=cols
    )
    ids = [e.id for e in first.items + second.items]
    assert ids == [1, 2, 3, 4, 5, 6]
    assert len(ids) == len(set(ids))


def test_invalid_cursor_and_limit(session):
    with pytest.raises(ValueError):
        paginate_query(session.query(Event), Event, limit=0)
    with pytest.raises(ValueError):
        paginate_query(session.query(Event), Event, cursor="%%%")


def test_demo_api():
    app = create_app(make_session(3))
    with TestClient(app) as client:
        r = client.get("/users", params={"limit": 2})
        assert r.status_code == 200
        assert r.json()["has_more"] is True
        assert client.get("/users", params={"cursor": "%%%"}).status_code == 400


def test_cli_defaults():
    args = build_parser().parse_args([])
    assert args.limit == 5
    assert args.users == 25
