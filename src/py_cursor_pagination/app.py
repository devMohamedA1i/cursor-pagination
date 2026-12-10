"""Demo FastAPI app using cursor pagination over SQLAlchemy rows."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from .core import paginate_query

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)


def make_session(user_count=25):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    session.add_all(User(id=i, name=f"user-{i}") for i in range(1, user_count + 1))
    session.commit()
    return session


def create_app(session=None):
    session = session or make_session()
    app = FastAPI(title="py-cursor-pagination demo", version="0.1.0")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/users")
    async def list_users(limit: int = 20, cursor: str | None = None):
        try:
            page = paginate_query(session.query(User), User, limit=limit, cursor=cursor)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "items": [{"id": u.id, "name": u.name} for u in page.items],
            "next_cursor": page.next_cursor,
            "has_more": page.has_more,
        }

    return app
