"""Read-only smoke checks for the local, same-origin Compose stack."""
import json
import os
from urllib.error import HTTPError
from urllib.request import urlopen

base = f"http://127.0.0.1:{int(os.environ.get('SC_WEB_PORT', '8080'))}"


def get(path):
    with urlopen(base + path, timeout=10) as response:
        return response.read()


def check():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    index = get("/")
    assert b'id="root"' in index and get("/orders/1") == index
    assert json.loads(get("/api/v1/health"))["status"] == "healthy"
    assert json.loads(get("/api/v1/ready"))["status"] == "ready"
    catalogue = json.loads(get("/api/v1/products?page_size=1"))
    assert catalogue["page_size"] == 1 and isinstance(catalogue["items"], list)
    try:
        get("/api/v1/admin/overview")
    except HTTPError as exc:
        assert exc.code == 401
    else:
        raise AssertionError("Anonymous dashboard request was accepted")
    print("SPA routing, API proxy, database-backed catalogue and admin guard passed")


if __name__ == "__main__":
    check()
