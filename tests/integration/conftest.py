from collections.abc import Generator

import orjson
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine, event
from sqlalchemy.orm import sessionmaker

import app.db.session as db_session
from app import db
from app.main import app


@pytest.fixture
def test_app(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        json_serializer=db_session.orjson_serializer,
        json_deserializer=orjson.loads,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(
        db_session, "SessionLocal", sessionmaker(bind=engine, autoflush=False)
    )

    try:
        with TestClient(app) as client:
            yield client
    finally:
        engine.dispose()
