from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


def test_issued_bill_is_visible_on_order(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    def get_request_db():
        with Session(engine, autoflush=False) as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, get_request_db)

    try:
        with TestClient(app) as client:
            user = client.post(
                "/v0/users",
                json={
                    "name": "Bill Test",
                    "email": "bill@example.com",
                    "kind": "client",
                },
            )
            assert user.status_code == 201, user.text
            order = client.post("/v0/orders", json={"user_id": user.json()["id"]})
            assert order.status_code == 201, order.text
            order_id = order.json()["id"]

            bill = client.post(
                "/v0/bills/",
                json={
                    "order_id": order_id,
                    "amount": 100,
                    "image_url": "https://example.com/bill.png",
                },
            )
            assert bill.status_code == 200, bill.text

            fetched_order = client.get(f"/v0/orders/{order_id}")
            assert fetched_order.status_code == 200, fetched_order.text
            assert fetched_order.json()["bill"] == bill.json()
    finally:
        engine.dispose()
