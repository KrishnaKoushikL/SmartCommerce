import os

# Select test environment before importing application modules
os.environ["APP_ENV"] = "test"

from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete, select, text
from app.models import IdempotencyKey, InventoryLog, Order, OrderItem, Product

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

    # Keep one rate-limit identity per test, independent of suite speed.
    with TestClient(app, client=(f"test-{uuid4().hex}", 50000)) as test_client:
        yield test_client


@pytest.fixture
def customer(client, records):
    return register_customer(client, records)


@pytest.fixture
def second_customer(client, records):
    return register_customer(client, records)


def register_customer(client, records):

    unique_id = uuid4().hex

    email = f"customer_{unique_id}@example.com"
    records["emails"].append(email)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test Customer",
            "email": email,
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 201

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
def admin(client, records):

    unique_id = uuid4().hex

    email = f"admin_{unique_id}@example.com"
    records["emails"].append(email)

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

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "id": user_id,
        "email": email,
        "headers": {
            "Authorization": f"Bearer {token}"
        }
    }


@pytest.fixture
def product_factory(client, admin, records):

    def create_product(stock=10, price="100.00"):

        unique_id = uuid4().hex

        records["products"].append(f"Test Product {unique_id}")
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

        assert response.status_code == 201

        return response.json()

    return create_product


@pytest.fixture
def records(verify_test_database):
    # Register UUID names before API calls so partial setup also gets cleaned.
    owned = {"emails": [], "products": []}
    yield owned
    with SessionLocal.begin() as db:
        if db.scalar(text("SELECT current_database()")) != "smartcommerce_test":
            pytest.exit("Refusing cleanup on unexpected database")
        users = select(User.id).where(User.email.in_(owned["emails"]))
        products = select(Product.id).where(Product.name.in_(owned["products"]))
        orders = select(Order.id).where(Order.user_id.in_(users))
        for model, condition in (
            (IdempotencyKey, IdempotencyKey.user_id.in_(users)),
            (OrderItem, OrderItem.order_id.in_(orders)),
            (Order, Order.user_id.in_(users)),
            (InventoryLog, InventoryLog.product_id.in_(products)),
            (Product, Product.id.in_(products)),
            (User, User.id.in_(users)),
        ):
            db.execute(delete(model).where(condition).execution_options(synchronize_session=False))
        assert db.scalar(users) is None
        assert db.scalar(products) is None
