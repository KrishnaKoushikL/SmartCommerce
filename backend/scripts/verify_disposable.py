"""Windows-only migration verification against a private temporary PostgreSQL cluster."""

import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import sys

import psycopg
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import URL

BIN = Path(
    "venv/qa-pg/node_modules/@embedded-postgres/windows-x64/native/bin"
).resolve()
BASE = "3e4284335145"
HEAD = "10c0a1010001"


def verify(connection, data):
    sql = connection.exec_driver_sql
    if (
        sql("SELECT current_database()").scalar_one() != "smartcommerce_test"
        or Path(sql("SHOW data_directory").scalar_one()).resolve() != data.resolve()
        or sql("SELECT host(inet_server_addr())").scalar_one() != "127.0.0.1"
    ):
        raise RuntimeError("Refusing non-disposable target")
    cfg = Config("alembic.ini")
    cfg.attributes["connection"] = connection
    assert not inspect(connection).get_table_names()
    command.upgrade(cfg, BASE)
    sql("""INSERT INTO products(name,category,stock_quantity,price,is_active)
           VALUES ('Lamp','Office',5,10,true),('Lamp','Office',0,12,false)""")
    sql("""INSERT INTO users(name,email,password_hash,role)
           VALUES ('Demo','qa@example.com','disabled','customer')""")
    sql("INSERT INTO orders(user_id,total_amount,status) VALUES (1,12,'pending')")
    sql(
        "INSERT INTO order_items(order_id,product_id,quantity,unit_price) VALUES (1,2,1,12)"
    )
    command.upgrade(cfg, HEAD)
    assert sql("SELECT count(DISTINCT sku) FROM products").scalar_one() == 2
    assert inspect(connection).get_unique_constraints("products")[0][
        "column_names"
    ] == ["sku"]
    sql("UPDATE products SET name='New name',price=30 WHERE id=2")
    assert sql("SELECT product_name,unit_price FROM order_items").one() == ("Lamp", 12)
    for statement, code in [
        ("UPDATE products SET stock_quantity=-1 WHERE id=1", "23514"),
        ("UPDATE order_items SET product_id=999", "23503"),
        ("UPDATE order_items SET quantity=0", "23514"),
        ("UPDATE orders SET status='invalid'", "23514"),
        ("UPDATE order_items SET product_name=NULL", "23502"),
    ]:
        try:
            with connection.begin_nested():
                sql(statement)
        except IntegrityError as exc:
            assert exc.orig.sqlstate == code
        else:
            raise AssertionError("Expected constraint failure")
    assert sql("SELECT stock_quantity FROM products WHERE id=1").scalar_one() == 5
    command.downgrade(cfg, BASE)
    assert "sku" not in {c["name"] for c in inspect(connection).get_columns("products")}
    assert sql("SELECT unit_price FROM order_items").scalar_one() == 12
    command.upgrade(cfg, HEAD)
    assert sql("SELECT product_name FROM order_items").scalar_one() == "New name"
    command.downgrade(cfg, "base")
    assert not set(inspect(connection).get_table_names()) - {"alembic_version"}
    command.upgrade(cfg, "head")
    command.check(cfg)
    assert sql("SELECT version_num FROM alembic_version").scalar_one() == HEAD
    print(
        "PASS fresh initialization, backfill, history, uniqueness, five constraints, savepoints, downgrade, re-upgrade and drift check"
    )


def run():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(
        prefix="phase11-", dir=Path("venv").resolve()
    ) as root:
        root = Path(root)
        data = root / "cluster"
        pw = secrets.token_hex(24)
        key = root / "init.txt"
        key.write_text(pw + "\n", encoding="ascii")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        def pg(exe, *args):
            subprocess.run(
                [BIN / (exe + ".exe"), "-D", data, *args],
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
            )

        pg(
            "initdb",
            "-U",
            "qa",
            "--auth=scram-sha-256",
            "--no-locale",
            "-E",
            "UTF8",
            "--pwfile=" + str(key),
        )
        pg(
            "pg_ctl",
            "-l",
            root / "server.log",
            "-o",
            f"-h 127.0.0.1 -p {port}",
            "-w",
            "start",
        )
        try:
            with psycopg.connect(
                host="127.0.0.1",
                port=port,
                user="qa",
                password=pw,
                dbname="postgres",
                autocommit=True,
            ) as admin:
                admin.execute("CREATE DATABASE smartcommerce_test")
            url = URL.create(
                "postgresql+psycopg", "qa", pw, "127.0.0.1", port, "smartcommerce_test"
            )
            os.environ.update(
                APP_ENV="test", DATABASE_URL=url.render_as_string(hide_password=False)
            )
            engine = create_engine(url, hide_parameters=True)
            try:
                with engine.begin() as connection:
                    verify(connection, data)
                if "--backend" in sys.argv:
                    subprocess.run(
                        [sys.executable, "-m", "pytest", "--tb=no",
                         "--cov=app", "--cov-fail-under=90", "--cov-report=term",
                         "--junitxml=htmlcov/disposable.xml"],
                        check=True,
                        env={**os.environ, "COVERAGE_FILE": str(root / ".coverage")},
                    )
                if "--browser" in sys.argv:
                    subprocess.run([sys.executable, "-m", "pytest", "tests/browser.py",
                                    "--tb=short", "--show-capture=stderr",
                                    "--junitxml=htmlcov/e2e.xml"], check=True)
                if {"--browser", "--backend"}.intersection(sys.argv):
                    with engine.connect() as check:
                        for table in ("products", "inventory_logs", "orders", "order_items",
                                      "users", "idempotency_keys"):
                            assert check.exec_driver_sql("SELECT count(*) FROM "+table).scalar_one() == 0
                    print("All disposable fixtures cleaned up")
            finally:
                engine.dispose()
        finally:
            pg("pg_ctl", "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    run()
