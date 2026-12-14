from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models import User
from app.repositories import product_repository
from app.utils.security import verify_password
from tests.conftest import TEST_PASSWORD
from tests.helpers import ORDERS, checkout, check_inventory

PRODUCTS = "/api/v1/products"
REGISTER = "/api/v1/auth/register"


def test_registration_boundaries(client, customer):
    data = dict(
        name="Customer", email=customer["email"].upper(), password=TEST_PASSWORD
    )
    assert client.post(REGISTER, json=data).status_code == 409
    assert client.post(REGISTER, json={**data, "role": "admin"}).status_code == 422
    profile = client.get("/api/v1/auth/me", headers=customer["headers"]).json()
    assert set(profile) == {"id", "email", "name", "created_at", "role"}
    with SessionLocal() as db:
        encoded = db.get(User, customer["id"]).password_hash
        valid = encoded.startswith("$argon2id$") and verify_password(
            TEST_PASSWORD, encoded
        )
        assert valid


@pytest.mark.parametrize("case", ["expired", "future", "missing-exp", "malformed-sub"])
def test_invalid_claims(client, case):
    now = datetime.now(UTC)
    claims = {"sub": "1", "iat": now, "exp": now + timedelta(minutes=1)}
    if case == "expired":
        claims.update(iat=now - timedelta(hours=1), exp=now - timedelta(seconds=30))
    elif case == "future":
        claims["iat"] = now + timedelta(seconds=30)
    elif case == "missing-exp":
        del claims["exp"]
    else:
        claims["sub"] = "not-an-id"
    value = jwt.encode(claims, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    result = client.get(ORDERS, headers={"Authorization": "Bearer " + value})
    assert result.status_code == 401 and result.headers["www-authenticate"] == "Bearer"


def test_product_lifecycle(client, admin, customer, product_factory):
    first, second = product_factory(), product_factory()
    assert first["sku"] != second["sku"]
    tag = uuid4().hex
    for product in (first, second):
        path = PRODUCTS + "/" + str(product["id"])
        patch = {"price": "29.75", "description": "Editor's pick", "category": tag}
        assert (
            client.patch(path, headers=customer["headers"], json=patch).status_code
            == 403
        )
        assert (
            client.patch(
                path, headers=admin["headers"], json={"price": None}
            ).status_code
            == 422
        )
        result = client.patch(path, headers=admin["headers"], json=patch)
        assert result.json()["price"] == "29.75"
    for page, p in enumerate((second, first), start=1):
        result = client.get(
            PRODUCTS,
            params={
                "category": tag.upper(),
                "page_size": 1,
                "page": page,
                "search": "editor's",
            },
        ).json()
        assert result["total_pages"] == 2 and result["items"][0]["id"] == p["id"]
    assert (
        client.get(PRODUCTS, params={"category": tag, "search": "unrelated"}).json()[
            "total"
        ]
        == 0
    )
    assert client.delete(path, headers=customer["headers"]).status_code == 403
    assert client.delete(path, headers=admin["headers"]).status_code == 200
    assert client.get(path).status_code == 404
    assert client.delete(path, headers=admin["headers"]).status_code == 404
    assert client.patch(path, headers=admin["headers"], json=patch).status_code == 404
    assert client.get(PRODUCTS, params={"category": tag}).json()["total"] == 1


def test_historical_price(client, product_factory, customer, admin):
    p = product_factory(price="12.50")
    result = client.post(ORDERS, **checkout(customer, p))
    assert result.status_code == 201
    path = PRODUCTS + "/" + str(p["id"])
    assert (
        client.patch(
            path, headers=admin["headers"], json={"price": "21.90"}
        ).status_code
        == 200
    )
    order = client.get(
        ORDERS + "/" + str(result.json()["id"]), headers=customer["headers"]
    ).json()
    assert order["items"][0]["unit_price"] == "12.50"
    assert order["total_amount"] == "37.50"


def test_restock_bounds(client, product_factory, admin, customer):
    p = product_factory()
    url = "/api/v1/inventory/restock"
    body = {"product_id": p["id"], "quantity": 1}
    assert client.post(url, headers=customer["headers"], json=body).status_code == 403
    for n, code in [(0, 422), (-1, 422), (2147483648, 422), (2147483647, 400)]:
        assert (
            client.post(
                url, headers=admin["headers"], json={**body, "quantity": n}
            ).status_code
            == code
        )
    check_inventory(p)
    assert (
        client.delete(
            PRODUCTS + "/" + str(p["id"]), headers=admin["headers"]
        ).status_code
        == 200
    )
    assert client.post(url, headers=admin["headers"], json=body).status_code == 404


def test_product_failure_rolls_back(client, admin, records, monkeypatch):
    name = "Temporary " + uuid4().hex
    records["products"].append(name)
    create = product_repository.create_product

    def fail(db, data):
        create(db, data)
        raise RuntimeError("controlled failure")

    monkeypatch.setattr(product_repository, "create_product", fail)
    with TestClient(app, raise_server_exceptions=False) as browser:
        r = browser.post(
            PRODUCTS,
            headers=admin["headers"],
            json={"name": name, "category": "QA", "price": "1.00", "stock_quantity": 5},
        )
        assert r.status_code == 500 and "controlled failure" not in r.text
    assert client.get(PRODUCTS, params={"search": name}).json()["total"] == 0


def test_auth_throttle(monkeypatch):
    monkeypatch.setattr(settings, "AUTH_RPM", 1)
    with TestClient(app, client=("auth-qa", 3000)) as local:
        assert local.post(REGISTER, json={}).status_code == 422
        assert local.post("/api/v1/auth/login", data={}).status_code == 429
        assert local.get(ORDERS).status_code == 401


def test_error_privacy_and_cors(client, monkeypatch):
    from app.traffic import logger

    logs = []
    monkeypatch.setattr(logger, "info", logs.append)
    marker = "probe11"
    r = client.post(REGISTER, json={"email": "bad", "name": "QA", "password": marker})
    assert r.status_code == 422 and marker not in r.text
    assert "input" not in r.json()["detail"][0]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"
    assert UUID(r.headers["x-request-id"]).version == 4
    assert logs and marker not in str(logs) and r.headers["x-request-id"] in logs[-1]
    for origin, code in [
        ("http://localhost:5173", 200),
        ("https://other.invalid", 400),
    ]:
        preflight = client.options(
            REGISTER,
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )
        assert preflight.status_code == code
        assert preflight.headers.get("access-control-allow-origin") == (
            origin if code == 200 else None
        )
