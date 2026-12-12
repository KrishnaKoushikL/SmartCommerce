import pytest
from tests.helpers import ORDERS, checkout, check_inventory, check_orders

pytestmark = pytest.mark.integration


def test_order_isolation(client, customer, second_customer, admin, product_factory):
    p = product_factory()
    order = client.post(ORDERS, **checkout(customer, p))
    path = f"{ORDERS}/{order.json()['id']}"
    other = second_customer["headers"]
    assert client.get(path, headers=other).status_code == 404
    assert client.post(path + "/cancel", headers=other).status_code == 404
    assert client.get(ORDERS, headers=other).json()["total"] == 0
    assert client.get(ORDERS, headers=customer["headers"]).json()["items"] == [order.json()]
    assert client.get(path, headers=admin["headers"]).json() == order.json()
    assert client.get(ORDERS + "/admin/all", headers=other).status_code == 403
    assert client.get("/api/v1/inventory/logs", headers=other).status_code == 403
    assert client.patch(path + "/status", headers=customer["headers"],
                        json={"status": "confirmed"}).status_code == 403
    assert client.post(ORDERS, **checkout(admin, p)).status_code == 403
    check_inventory(p, ("ORDER", -3))


def test_rejected_requests(client, customer, product_factory):
    assert client.get(ORDERS).status_code == 401
    assert client.get(ORDERS, headers={"Authorization": "Bearer invalid"}).status_code == 401
    login = client.post("/api/v1/auth/login",
                        data={"username": customer["email"], "password": "wrong"})
    assert login.status_code == 401
    p = product_factory()
    request = checkout(customer, p)
    assert client.post(ORDERS, headers=customer["headers"], json=request["json"]).status_code == 422
    line = request["json"]["items"][0]
    for items in ([line, line], [{**line, "quantity": 0}], [{**line, "unit_price": 0}]):
        assert client.post(ORDERS, headers=request["headers"], json={"items": items}).status_code == 422
    check_orders(customer, [], [p])
    check_inventory(p)
