from decimal import Decimal

import pytest

from tests.helpers import checkout, ORDERS

URL = "/api/v1/admin/overview"


@pytest.mark.integration
def test_overview(client, customer, admin, product_factory):
    assert client.get(URL).status_code == 401
    assert client.get(URL, headers=customer["headers"]).status_code == 403

    def snapshot():
        response = client.get(URL, headers=admin["headers"])
        assert response.status_code == 200
        return response.json()

    before = snapshot()
    p = product_factory(stock=5, price="123.45")
    assert p["category"] in client.get("/api/v1/categories").json()
    response = client.post(ORDERS, **checkout(customer, p))
    assert response.status_code == 201
    pending = snapshot()
    assert pending["revenue"] == before["revenue"]
    assert pending["orders"] == before["orders"] + 1
    assert pending["products"] == before["products"] + 1
    assert pending["units"] == before["units"] + 2
    assert pending["inventory"][1]["value"] == before["inventory"][1]["value"] + 1
    assert pending["customers"] >= 1
    for state in ("confirmed", "shipped", "delivered"):
        result = client.patch(f"{ORDERS}/{response.json()['id']}/status",
                              headers=admin["headers"], json={"status": state})
        assert result.status_code == 200
    after = snapshot()
    assert Decimal(after["revenue"]) - Decimal(before["revenue"]) == Decimal("370.35")
    assert len(after["sales"]) == 7
    assert sum(Decimal(x["value"]) for x in after["sales"]) - sum(
        Decimal(x["value"]) for x in before["sales"]) == Decimal("370.35")
    assert sum(row["value"] for row in after["statuses"]) == after["orders"]

