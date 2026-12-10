from uuid import UUID

from fastapi.testclient import TestClient


def test_issued_bill_is_visible_on_order(test_app: TestClient):
    user = test_app.post(
        "/v0/users",
        json={
            "name": "Bill Test",
            "email": "bill@example.com",
            "kind": "client",
        },
    )
    assert user.status_code == 201, user.text
    order = test_app.post("/v0/orders", json={"user_id": user.json()["id"]})
    assert order.status_code == 201, order.text
    order_id = order.json()["id"]

    bill = test_app.post(
        "/v0/bills/",
        json={
            "order_id": order_id,
            "amount": 100,
            "image_url": "https://example.com/bill.png",
        },
    )
    assert bill.status_code == 200, bill.text

    issued_bill = bill.json()
    UUID(issued_bill["id"])
    assert issued_bill["order_id"] == order_id
    assert issued_bill["amount"] == 100
    assert issued_bill["currency"] == "INR"
    assert issued_bill["paid"] is False
    assert issued_bill["image_url"] == "https://example.com/bill.png"

    fetched_order = test_app.get(f"/v0/orders/{order_id}")
    assert fetched_order.status_code == 200, fetched_order.text
    assert fetched_order.json()["bill"] == issued_bill
