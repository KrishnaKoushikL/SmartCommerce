import pytest


@pytest.mark.integration
def test_health_endpoint(client):

    response = client.get("/api/v1/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


@pytest.mark.integration
def test_customer_authentication(client, customer):

    response = client.get(
        "/api/v1/auth/me",
        headers=customer["headers"]
    )

    assert response.status_code == 200

    assert response.json()["role"] == "customer"

    assert response.json()["id"] == customer["id"]


@pytest.mark.integration
def test_admin_authentication(client, admin):

    response = client.get(
        "/api/v1/auth/admin-check",
        headers=admin["headers"]
    )

    assert response.status_code == 200


@pytest.mark.integration
def test_product_creation(client, product_factory):

    product = product_factory(
        stock=10,
        price="100.00"
    )

    response = client.get(
        f"/api/v1/products/{product['id']}"
    )

    assert response.status_code == 200

    assert response.json()["stock_quantity"] == 10

    assert response.json()["price"] == "100.00"