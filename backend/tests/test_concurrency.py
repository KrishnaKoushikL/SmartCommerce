from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from app.main import app


@pytest.mark.integration
@pytest.mark.concurrency
def test_concurrent_orders_prevent_overselling(
    client,
    customer,
    product_factory
):

    product = product_factory(
        stock=10,
        price="100.00"
    )

    product_id = product["id"]

    # Register a second customer
    email = f"customer_{uuid4().hex}@example.com"
    password = "SmartCommerce@Test123"

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Second Customer",
            "email": email,
            "password": password
        }
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    assert login.status_code == 200

    second_token = login.json()["access_token"]

    second_headers = {
        "Authorization": f"Bearer {second_token}"
    }

    barrier = Barrier(2, timeout=30)

    def place_order(headers, quantity):

        request_headers = {
            **headers,
            "Idempotency-Key": uuid4().hex
        }

        with TestClient(app) as thread_client:

            barrier.wait()

            response = thread_client.post(
                "/api/v1/orders",
                headers=request_headers,
                json={
                    "items": [
                        {
                            "product_id": product_id,
                            "quantity": quantity
                        }
                    ]
                }
            )

            return {
                "status_code": response.status_code,
                "quantity": quantity,
                "body": response.json()
            }

    with ThreadPoolExecutor(max_workers=2) as executor:

        future_a = executor.submit(
            place_order,
            customer["headers"],
            7
        )

        future_b = executor.submit(
            place_order,
            second_headers,
            6
        )

        result_a = future_a.result()
        result_b = future_b.result()

    results = [result_a, result_b]

    print("\nCustomer A:", result_a)
    print("\nCustomer B:", result_b)

    status_codes = sorted(
        result["status_code"]
        for result in results
    )

    assert status_codes == [201, 409], results

    successful_order = next(
        result for result in results
        if result["status_code"] == 201
    )

    failed_order = next(
        result for result in results
        if result["status_code"] == 409
    )

    assert "Insufficient stock" in (
        failed_order["body"]["detail"]
    )

    expected_stock = (
        10 - successful_order["quantity"]
    )

    stock_response = client.get(
        f"/api/v1/products/{product_id}"
    )

    assert stock_response.status_code == 200

    actual_stock = stock_response.json()[
        "stock_quantity"
    ]

    print("\nInitial stock: 10")
    print("Successful quantity:",
          successful_order["quantity"])
    print("Expected stock:", expected_stock)
    print("Actual stock:", actual_stock)

    assert actual_stock == expected_stock
    assert actual_stock >= 0

    print("\nOVERSELLING PREVENTION VERIFIED")