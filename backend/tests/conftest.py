import os

# Select test environment before importing application modules
os.environ["APP_ENV"] = "test"

from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database import engine, SessionLocal
from app.models.user import User
from app.utils.security import hash_password


TEST_PASSWORD = "SmartCommerce@Test123"


@pytest.fixture(scope="session", autouse=True)
def verify_test_database():

    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != "smartcommerce_test":
            pytest.exit(
                "Unsafe database detected. Testing stopped."
            )

    yield

    engine.dispose()


@pytest.fixture
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def customer(client):

    unique_id = uuid4().hex

    email = f"customer_{unique_id}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test Customer",
            "email": email,
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 201, response.text

    user = response.json()

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": TEST_PASSWORD
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "id": user["id"],
        "email": email,
        "headers": {
            "Authorization": f"Bearer {token}"
        }
    }


@pytest.fixture
def admin(client):

    unique_id = uuid4().hex

    email = f"admin_{unique_id}@example.com"

    with SessionLocal() as db:

        user = User(
            name="Test Administrator",
            email=email,
            password_hash=hash_password(TEST_PASSWORD),
            role="admin"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        user_id = user.id

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {
        "id": user_id,
        "email": email,
        "headers": {
            "Authorization": f"Bearer {token}"
        }
    }


@pytest.fixture
def product_factory(client, admin):

    def create_product(stock=10, price="100.00"):

        unique_id = uuid4().hex

        response = client.post(
            "/api/v1/products",
            headers=admin["headers"],
            json={
                "name": f"Test Product {unique_id}",
                "description": "Automated testing product",
                "category": "Testing",
                "price": price,
                "stock_quantity": stock
            }
        )

        assert response.status_code == 201, response.text

        return response.json()

    return create_product