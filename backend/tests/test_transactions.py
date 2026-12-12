import pytest
from app.repositories import idempotency_repository
from tests.helpers import ORDERS, checkout, check_inventory, check_orders


@pytest.mark.integration
def test_failure_after_flush(client, customer, product_factory, monkeypatch):
    p, q = product_factory(), product_factory()
    request = checkout(customer, p)
    request["json"]["items"].append({"product_id": q["id"], "quantity": 2})
    complete = idempotency_repository.complete_idempotency_key

    def fail(**kwargs):
        complete(**kwargs)
        raise RuntimeError("Injected after linking order")

    with monkeypatch.context() as patch:
        patch.setattr(idempotency_repository, "complete_idempotency_key", fail)
        with pytest.raises(RuntimeError, match="Injected after linking order"):
            client.post(ORDERS, **request)

    check_orders(customer, [], [p, q])
    check_inventory(p)
    check_inventory(q)
    retry = client.post(ORDERS, **request)
    assert retry.status_code == 201
    check_orders(customer, [retry.json()["id"]], [p, q])
    check_inventory(p, ("ORDER", -3))
    check_inventory(q, ("ORDER", -2))
