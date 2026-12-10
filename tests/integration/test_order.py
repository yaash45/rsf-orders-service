from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError


@pytest.fixture
def order_user_ids(test_app: TestClient) -> list[str]:
    user_ids = []
    for name in ("Alice", "Bob"):
        response = test_app.post(
            "/v0/users",
            json={
                "name": name,
                "email": f"{name.lower()}@example.com",
                "kind": "client",
            },
        )
        assert response.status_code == 201, response.text
        user_ids.append(response.json()["id"])
    return user_ids


@pytest.fixture
def order_variant_ids(test_app: TestClient) -> dict[int, str]:
    response = test_app.post(
        "/v0/products",
        json=[
            {
                "name": "Cleaner",
                "available_variants": [
                    {"size": 250, "unit": "mL", "kind": "spray"},
                    {"size": 500, "unit": "mL", "kind": "spray"},
                ],
            }
        ],
    )
    assert response.status_code == 201, response.text
    (product,) = response.json()
    response = test_app.get(f"/v0/products/{product['id']}/variants")
    assert response.status_code == 200, response.text
    return {variant["size"]: variant["id"] for variant in response.json()}


def test_create_and_fetch_order(
    test_app: TestClient, order_user_ids, order_variant_ids
):
    user_id, _ = order_user_ids
    items = [{"product_variant_id": order_variant_ids[250], "quantity": 2}]

    response = test_app.post("/v0/orders", json={"user_id": user_id, "items": items})
    assert response.status_code == 201, response.text
    created = response.json()
    order_id = created["id"]
    UUID(order_id)
    assert created["user_id"] == user_id
    assert created["status"] == "pending"
    assert created["items"] == items

    response = test_app.get(f"/v0/orders/{order_id}")
    assert response.status_code == 200, response.text
    order = response.json()
    assert order["id"] == order_id
    assert order["user_id"] == user_id
    assert order["status"] == "pending"
    assert order["items"] == items
    assert order["bill"] is None


def test_fetch_unknown_order_returns_404(test_app: TestClient):
    response = test_app.get(f"/v0/orders/{uuid4()}")
    assert response.status_code == 404, response.text


def test_list_orders_by_user(test_app: TestClient, order_user_ids):
    user_id, other_user_id = order_user_ids
    url = f"/v0/orders/user/{user_id}"
    response = test_app.get(url)
    assert response.status_code == 200, response.text
    assert response.json() == []

    order_ids = set()
    for owner in (user_id, user_id, other_user_id):
        response = test_app.post("/v0/orders", json={"user_id": owner})
        assert response.status_code == 201, response.text
        if owner == user_id:
            order_ids.add(response.json()["id"])

    response = test_app.get(url)
    assert response.status_code == 200, response.text
    orders = response.json()
    assert len(orders) == 2
    assert {order["id"] for order in orders} == order_ids
    assert all(order["user_id"] == user_id for order in orders)


@pytest.mark.xfail(
    strict=True,
    raises=ValidationError,
    reason="The update response cannot serialize ORM order items",
)
def test_update_empty_order_persists_items(
    test_app: TestClient, order_user_ids, order_variant_ids
):
    user_id, _ = order_user_ids
    response = test_app.post("/v0/orders", json={"user_id": user_id})
    assert response.status_code == 201, response.text
    order_id = response.json()["id"]
    items = [{"product_variant_id": order_variant_ids[250], "quantity": 2}]

    response = test_app.put(
        f"/v0/orders/{order_id}/items", json={"id": order_id, "items": items}
    )
    assert response.status_code == 200, response.text
    assert response.json()["id"] == order_id
    assert response.json()["items"] == items

    response = test_app.get(f"/v0/orders/{order_id}")
    assert response.status_code == 200, response.text
    assert response.json()["items"] == items


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Removing an order item attempts to clear its primary-key order_id",
)
def test_update_order_items_replaces_and_persists_items(
    test_app: TestClient, order_user_ids, order_variant_ids
):
    user_id, _ = order_user_ids
    response = test_app.post(
        "/v0/orders",
        json={
            "user_id": user_id,
            "items": [
                {"product_variant_id": order_variant_ids[250], "quantity": 2},
                {"product_variant_id": order_variant_ids[500], "quantity": 1},
            ],
        },
    )
    assert response.status_code == 201, response.text
    order_id = response.json()["id"]
    items = [{"product_variant_id": order_variant_ids[500], "quantity": 3}]

    response = test_app.put(
        f"/v0/orders/{order_id}/items", json={"id": order_id, "items": items}
    )
    assert response.status_code == 200, response.text
    assert response.json()["id"] == order_id
    assert response.json()["items"] == items

    response = test_app.get(f"/v0/orders/{order_id}")
    assert response.status_code == 200, response.text
    assert response.json()["items"] == items


def test_reject_order_with_nonpositive_quantity(
    test_app: TestClient, order_user_ids, order_variant_ids
):
    user_id, _ = order_user_ids
    response = test_app.post(
        "/v0/orders",
        json={
            "user_id": user_id,
            "items": [{"product_variant_id": order_variant_ids[250], "quantity": 0}],
        },
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"][0]["loc"] == ["body", "items", 0, "quantity"]

    response = test_app.get(f"/v0/orders/user/{user_id}")
    assert response.status_code == 200, response.text
    assert response.json() == []
