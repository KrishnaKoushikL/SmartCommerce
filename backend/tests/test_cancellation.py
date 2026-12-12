import pytest
from tests.helpers import ORDERS, checkout, race, check_inventory

pytestmark = pytest.mark.integration


@pytest.mark.concurrency
def test_cancel_once(client, customer, admin, product_factory):
    p = product_factory()
    item = {"product_id": p["id"], "quantity": 4}
    restock = client.post("/api/v1/inventory/restock", headers=admin["headers"], json=item)
    assert restock.status_code == 200
    order = client.post(ORDERS, **checkout(customer, p))
    assert order.status_code == 201
    path = f"{ORDERS}/{order.json()['id']}"
    results = race(path + "/cancel", {"headers": customer["headers"]})
    assert all(r.status_code == 200 for r in results)
    assert {r.json()["message"] for r in results} == {
        "Order cancelled successfully", "Order already cancelled"}
    assert client.post(path + "/cancel", headers=customer["headers"]).status_code == 200
    assert client.get(path, headers=customer["headers"]).json()["status"] == "cancelled"
    check_inventory(p, ("RESTOCK", 4), ("ORDER", -3), ("CANCELLATION", 3))
    logs = client.get("/api/v1/inventory/logs", headers=admin["headers"],
                      params={"product_id": p["id"]})
    assert [row["quantity_change"] for row in logs.json()["items"]] == [3, -3, 4, 10]


def test_shipment_blocks_cancellation(client, customer, admin, product_factory):
    p = product_factory()
    order = client.post(ORDERS, **checkout(customer, p))
    path = f"{ORDERS}/{order.json()['id']}"
    for status, code in [("shipped", 409), ("confirmed", 200), ("shipped", 200)]:
        response = client.patch(path + "/status", headers=admin["headers"],
                                json={"status": status})
        assert response.status_code == code
    assert client.post(path + "/cancel", headers=customer["headers"]).status_code == 409
    check_inventory(p, ("ORDER", -3))
