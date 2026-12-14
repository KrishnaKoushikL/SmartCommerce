"""Build a fresh loopback bundle once per browser test session."""
import json
import os
from pathlib import Path
import socket
import subprocess
from threading import Thread
import time
from uuid import uuid4

import pytest
import uvicorn

from app.main import app
from tests.conftest import TEST_PASSWORD

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


@pytest.fixture(scope="module", autouse=True)
def browser_bundle():
    subprocess.run(
        ["node", "node_modules/vite/bin/vite.js", "build", "--mode", "test",
         "--outDir", "dist/test"],
        cwd=FRONTEND, check=True, timeout=120,
        env={**os.environ, "VITE_API_URL": "http://127.0.0.1:18000/api/v1"},
    )
    assert (FRONTEND / "dist/test/index.html").is_file()


@pytest.mark.parametrize("browser", ["chrome", "firefox", "webkit"])
def test_browser(records, admin, client, browser):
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
        # Linux retains recently closed connections in TIME_WAIT between engines.
        # Set this before every bind, including the first. Do not use SO_REUSEPORT.
        if os.name == "posix":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 18000))
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.1)
            assert server.started
            subprocess.run(["node", "tests/browser.mjs", browser], check=True, timeout=240,
                           cwd=FRONTEND,
                           input=json.dumps(dict(email=email, admin=admin["email"],
                                                 password=TEST_PASSWORD, product=product,
                                                 title=title)), text=True)
        finally:
            server.should_exit = True
            thread.join(10)
