"""Explicit browser test. Build frontend first, then pytest tests/browser.py."""
import json
from pathlib import Path
import socket
import subprocess
from threading import Thread
import time
from uuid import uuid4

import uvicorn

from app.main import app
from tests.conftest import TEST_PASSWORD


def test_browser(records, admin, client):
    suffix = uuid4().hex
    email = f"shopper_{suffix}@example.com"
    records["emails"].append(email)
    for name, image, category, price in [
        ("Studio Headphones", "audio", "Audio", 4499),
        ("Glide Mouse", "mouse", "Accessories", 1299),
        ("Type Keyboard", "keyboard", "Accessories", 3499),
        ("Arc Headphones", "audio", "Audio", 5999),
    ]:
        title = f"{name} {suffix[:6].upper()}"
        records["products"].append(title)
        response = client.post("/api/v1/products", headers=admin["headers"], json={
            "name": title, "category": category, "price": price, "stock_quantity": 5,
            "image_url": f"/{image}.svg", "description": "Browser integration fixture",
        })
        assert response.status_code == 201
    product = response.json()
    title = f"Desk lamp {suffix}"
    records["products"].append(title)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8000))
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.1)
            assert server.started
            subprocess.run(["node", "tests/browser.mjs"], check=True, timeout=240,
                           cwd=Path(__file__).resolve().parents[2] / "frontend",
                           input=json.dumps(dict(email=email, admin=admin["email"],
                                                 password=TEST_PASSWORD, product=product,
                                                 title=title)), text=True)
        finally:
            server.should_exit = True
            thread.join(10)
