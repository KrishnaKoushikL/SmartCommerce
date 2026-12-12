from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal
from app.main import app
from app.models import InventoryLog, Product, Order, OrderItem, IdempotencyKey

ORDERS = "/api/v1/orders"


def checkout(user, product, quantity=3):
    return dict(
        headers={**user["headers"], "Idempotency-Key": uuid4().hex},
        json={"items": [{"product_id": product["id"], "quantity": quantity}]},
    )


def race(path, request):
    start = Barrier(2, timeout=30)

    def post():
        with TestClient(app) as client:
            start.wait()
            return client.post(path, **request)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(post) for _ in range(2)]
        return [future.result() for future in futures]


def check_inventory(product, *changes):
    pid = product["id"]
    expected = [("INITIAL_STOCK", product["stock_quantity"]), *changes]
    with SessionLocal() as db:
        logs = db.execute(
            select(InventoryLog.operation_type, InventoryLog.quantity_change)
            .where(InventoryLog.product_id == pid).order_by(InventoryLog.id)
        ).all()
        assert logs == expected
        assert db.get(Product, pid).stock_quantity == sum(q for _, q in expected)


def check_orders(user, ids, products):
    with SessionLocal() as db:
        orders = db.scalars(select(Order.id).where(Order.user_id == user["id"]))
        keys = db.scalars(select(IdempotencyKey.order_id).where(
            IdempotencyKey.user_id == user["id"]))
        lines = db.scalars(select(OrderItem.order_id).where(
            OrderItem.product_id.in_([p["id"] for p in products])))
        assert sorted(orders) == sorted(ids)
        assert sorted(keys) == sorted(ids)
        assert sorted(lines) == sorted(ids * len(products))
