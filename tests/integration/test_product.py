from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

INITIAL_VARIANT = {"size": 250, "unit": "mL", "kind": "spray"}
NEW_VARIANT = {"size": 1, "unit": "L", "kind": "bottle"}


@pytest.fixture
def products(test_app: TestClient):
    response = test_app.post(
        "/v0/products",
        json=[
            {
                "name": "Glass Cleaner",
                "description": "For windows",
                "available_variants": [INITIAL_VARIANT],
            },
            {"name": "Hand Soap"},
        ],
    )
    assert response.status_code == 201, response.text
    by_name = {product["name"]: product for product in response.json()}
    assert len(response.json()) == 2
    assert set(by_name) == {"Glass Cleaner", "Hand Soap"}
    return by_name


def test_register_and_fetch_products(test_app: TestClient, products):
    for name, description, variants in [
        ("Glass Cleaner", "For windows", [INITIAL_VARIANT]),
        ("Hand Soap", None, []),
    ]:
        product = products[name]
        UUID(product["id"])
        assert product["description"] == description
        assert product["available_variants"] == variants

        response = test_app.get(f"/v0/products/{product['id']}")
        assert response.status_code == 200, response.text
        fetched = response.json()
        assert fetched["id"] == product["id"]
        assert fetched["name"] == name
        assert fetched["description"] == description
        assert fetched["available_variants"] == variants


def test_list_variants_by_product(test_app: TestClient, products):
    product_id = products["Glass Cleaner"]["id"]
    response = test_app.get(f"/v0/products/{product_id}/variants")
    assert response.status_code == 200, response.text
    (variant,) = response.json()
    UUID(variant["id"])
    assert variant["product_id"] == product_id
    assert {field: variant[field] for field in INITIAL_VARIANT} == INITIAL_VARIANT

    other_id = products["Hand Soap"]["id"]
    response = test_app.get(f"/v0/products/{other_id}/variants")
    assert response.status_code == 200, response.text
    assert response.json() == []


def test_add_variants(test_app: TestClient, products):
    product_id = products["Glass Cleaner"]["id"]
    url = f"/v0/products/{product_id}/variants"
    response = test_app.get(url)
    assert response.status_code == 200, response.text
    (original,) = response.json()

    response = test_app.post(url, json=[NEW_VARIANT])
    assert response.status_code == 201, response.text
    (added,) = response.json()
    UUID(added["id"])
    assert added["id"] != original["id"]
    assert added["product_id"] == product_id
    assert {field: added[field] for field in NEW_VARIANT} == NEW_VARIANT

    response = test_app.get(url)
    assert response.status_code == 200, response.text
    assert len(response.json()) == 2
    assert {variant["id"]: variant for variant in response.json()} == {
        original["id"]: original,
        added["id"]: added,
    }

    other_id = products["Hand Soap"]["id"]
    response = test_app.get(f"/v0/products/{other_id}/variants")
    assert response.status_code == 200, response.text
    assert response.json() == []


def test_product_id_map(test_app: TestClient, products):
    response = test_app.get("/v0/productIdMap")
    assert response.status_code == 200, response.text
    assert response.json() == {
        product["id"]: name for name, product in products.items()
    }


def test_missing_product_returns_404(test_app: TestClient):
    response = test_app.get(f"/v0/products/{uuid4()}")
    assert response.status_code == 404, response.text


def test_invalid_variant_unit_creates_no_products(test_app: TestClient):
    response = test_app.get("/v0/productIdMap")
    assert response.status_code == 200, response.text
    assert response.json() == {}

    response = test_app.post(
        "/v0/products",
        json=[
            {"name": "Hand Soap"},
            {
                "name": "Glass Cleaner",
                "available_variants": [{**INITIAL_VARIANT, "unit": "gallon"}],
            },
        ],
    )
    assert response.status_code == 422, response.text
    (error,) = response.json()["detail"]
    assert error["loc"] == ["body", 1, "available_variants", 0, "unit"]

    response = test_app.get("/v0/productIdMap")
    assert response.status_code == 200, response.text
    assert response.json() == {}
