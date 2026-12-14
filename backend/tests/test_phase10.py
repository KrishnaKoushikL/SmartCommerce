from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter
from uuid import uuid4

from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError
from sqlalchemy import event

from app import catalogue_cache
from app.config import settings
from app.database import engine
from app.main import app
from app.traffic import Window
from tests.helpers import ORDERS, checkout, check_inventory


class MemoryCache:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, nx=False, ex=None):
        if not nx or key not in self.data:
            self.data[key] = value


def test_cache(client, product_factory, customer, admin, monkeypatch):
    cache = MemoryCache()
    monkeypatch.setattr(catalogue_cache, "client", cache)
    product = product_factory(stock=5)

    def stock():
        response = client.get("/api/v1/products", params={"search": product["sku"]})
        assert response.status_code == 200
        return next(x["stock_quantity"] for x in response.json()["items"]
                    if x["id"] == product["id"])

    assert stock() == 5
    calls = []
    def record(*args):
        calls.append(1)

    event.listen(engine, "before_cursor_execute", record)
    try:
        assert stock() == 5
        assert not calls
    finally:
        event.remove(engine, "before_cursor_execute", record)
    response = client.post(ORDERS, **checkout(customer, product))
    assert response.status_code == 201 and stock() == 2
    cancel = client.post(f"{ORDERS}/{response.json()['id']}/cancel", headers=customer["headers"])
    assert cancel.status_code == 200 and stock() == 5
    restock = client.post("/api/v1/inventory/restock", headers=admin["headers"],
                          json={"product_id": product["id"], "quantity": 4})
    assert restock.status_code == 200 and stock() == 9

    def offline(*args, **kwargs):
        raise ConnectionError("offline")

    monkeypatch.setattr(cache, "get", offline)
    monkeypatch.setattr(cache, "set", offline)
    catalogue_cache.invalidate()
    assert stock() == 9


def test_search_snapshot_and_cart(client, customer, second_customer, admin, product_factory, records):
    p = product_factory(stock=4)
    assert p["sku"] == f"SC-{p['id']}"
    request = checkout(customer, p)
    item = request["json"]["items"][0]
    item["expected_price"] = "99.00"
    def preview():
        return client.post("/api/v1/cart/validate", json=request["json"]).json()
    assert preview()["items"][0]["issue"] == "Price changed"
    assert client.post(ORDERS, **request).status_code == 409
    item.update(expected_price=p["price"], quantity=5)
    assert preview()["items"][0]["issue"] == "Insufficient stock"
    item["quantity"] = 3
    assert preview()["valid"]
    response = client.post(ORDERS, **request)
    assert response.status_code == 201
    oid = response.json()["id"]
    path = "/api/v1/products/" + str(p["id"])
    name = "Renamed " + uuid4().hex
    records["products"].append(name)
    updated = client.patch(path, headers=admin["headers"], json={"name": name})
    assert updated.json()["sku"] == p["sku"]
    assert client.delete(path, headers=admin["headers"]).status_code == 200
    assert preview()["items"][0]["issue"] == "Unavailable"
    # Key replay must still work even though this line is no longer sellable.
    assert client.post(ORDERS, **request).json() == response.json()
    for user, url in [(customer, ORDERS), (admin, ORDERS+"/admin/all")]:
        for term in (p["name"].lower(), "#"+str(oid)):
            result = client.get(url, headers=user["headers"], params={"search": term}).json()
            assert any(o["id"] == oid and o["items"][0]["product_name"] == p["name"]
                       for o in result["items"])
    for params in ({"search": name}, {"search": p["name"], "status": "shipped"}):
        assert client.get(ORDERS, headers=customer["headers"], params=params).json()["total"] == 0
    other = client.get(ORDERS, headers=second_customer["headers"], params={"search": p["name"]})
    assert other.json()["total"] == 0
    beyond = client.get(ORDERS, headers=customer["headers"], params={"page": 2}).json()
    assert beyond["items"] == [] and beyond["total"] == 1


def test_limits_and_request_id(monkeypatch):
    monkeypatch.setattr(settings, "API_RPM", 1)
    with TestClient(app, client=("limit-check", 1234)) as local:
        first = local.get(ORDERS)
        limited = local.get(ORDERS)
        assert first.status_code == 401 and limited.status_code == 429
        assert 0 < int(limited.headers["retry-after"]) <= 60
        assert limited.headers["x-request-id"] != first.headers["x-request-id"]
        assert local.get("/api/v1/health").status_code == 200
    window = Window()
    monkeypatch.setattr("app.traffic.monotonic", lambda: 0)
    assert window.check("test", 1) == 0
    assert window.check("test", 1) == 60
    monkeypatch.setattr("app.traffic.monotonic", lambda: 60)
    assert window.check("test", 1) == 0


def test_bounded_load(customer, product_factory):
    p = product_factory(stock=3)
    def place(_):
        with TestClient(app) as client:
            start = perf_counter()
            result = client.post(ORDERS, **checkout(customer, p, quantity=1))
            return result.status_code, round((perf_counter() - start)*1000, 1)

    started = perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(place, range(8)))
    elapsed = perf_counter() - started
    codes, times = zip(*results, strict=True)
    print("Load: 8 requests / 4 workers, seconds", round(elapsed, 2),
          "median ms", median(times), "max ms", max(times), "statuses", sorted(codes))
    assert sorted(codes) == [201]*3 + [409]*5
    check_inventory(p, *[("ORDER", -1)]*3)
