"""Fixed-size, rollback-only service benchmark on the isolated test DB."""
import os
os.environ["APP_ENV"] = "test"

from statistics import median
from time import perf_counter
from uuid import uuid4

from sqlalchemy import event, text
from app.database import SessionLocal
from app.models import Order, OrderItem, Product, User
from app.services import order_service, product_service


def measure(db, label, fetch):
    queries = []
    def count(*args):
        queries.append(1)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", count)
    samples = []
    for i in range(8):
        db.expire_all()
        queries.clear()
        start = perf_counter()
        result = fetch()
        duration = (perf_counter() - start) * 1000
        assert result["total"] == 12 and len(result["items"]) == 10
        if i:
            samples.append(round(duration, 1))
    event.remove(connection, "before_cursor_execute", count)
    print(label, "queries", len(queries), "median ms", median(samples), samples, flush=True)


def run():
    with SessionLocal() as db:
        if db.scalar(text("SELECT current_database()")) != "smartcommerce_test":
            raise SystemExit("Unexpected target")
        print("schema", db.scalar(text("SELECT version_num FROM alembic_version")), flush=True)
        tag = uuid4().hex
        user = User(name="Benchmark", email=tag+"@example.com", password_hash="disabled")
        db.add(user)
        db.flush()
        uid = user.id
        products = [Product(name=f"Desk {i}", price=10, stock_quantity=5,
                            category=tag) for i in range(12)]
        orders = [Order(user_id=uid, total_amount=10) for _ in products]
        db.add_all(products + orders)
        db.flush()
        for p, o in zip(products, orders, strict=True):
            line = OrderItem(order_id=o.id, product_id=p.id, quantity=1, unit_price=10)
            line.product_name = p.name
            db.add(line)
        db.flush()
        measure(db, "orders", lambda: order_service.list_orders(db, 1, 10, uid))
        measure(db, "catalogue", lambda: product_service.list_products(db, 1, 10, category=tag))
        db.rollback()


if __name__ == "__main__":
    run()
