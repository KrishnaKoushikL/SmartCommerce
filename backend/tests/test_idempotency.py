import pytest
from tests.helpers import ORDERS, checkout, race, check_inventory, check_orders

pytestmark = pytest.mark.integration


@pytest.mark.concurrency
def test_duplicate_checkout(client, customer, product_factory):
    product = product_factory(stock=3)
    request = checkout(customer, product)
    a, b = race(ORDERS, request)
    assert a.status_code == b.status_code == 201
    assert a.json() == b.json()
    retry = client.post(ORDERS, **request)
    assert retry.status_code == 201 and retry.json() == a.json()
    request["json"]["items"][0]["quantity"] = 2
    conflict = client.post(ORDERS, **request)
    assert conflict.status_code == 409
    assert "different request" in conflict.json()["detail"]
    check_orders(customer, [a.json()["id"]], [product])
    check_inventory(product, ("ORDER", -3))


def test_normalized_cart_and_user_scope(client, customer, second_customer, product_factory):
    p, q = product_factory(price="1.25"), product_factory(price="2.10")
    request = checkout(customer, p)
    request["json"]["items"].append({"product_id": q["id"], "quantity": 2})
    first = client.post(ORDERS, **request)
    assert first.status_code == 201
    assert first.json()["total_amount"] == "7.95"
    request["json"]["items"].reverse()
    assert client.post(ORDERS, **request).json() == first.json()
    request["headers"].update(second_customer["headers"])
    second = client.post(ORDERS, **request)
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]
    assert second.json()["user_id"] == second_customer["id"]
    check_inventory(p, ("ORDER", -3), ("ORDER", -3))
    check_inventory(q, ("ORDER", -2), ("ORDER", -2))
