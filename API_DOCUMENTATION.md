# Phase 9 API additions

Local API base is http://127.0.0.1:8000/api/v1. Interactive schema is at /docs on the same host.

## GET /categories
Public. Returns a sorted array of distinct active product category strings, independent of catalogue pagination. Pass a selected value as the category query parameter to GET /products.

## GET /admin/overview
Requires a bearer token and the admin role. Missing or invalid credentials return 401, customers receive 403. No query parameters. The response contains:

- products and units count active products and their stock. customers counts users with the customer role.
- orders counts all orders. statuses contains name and value for each observed status.
- revenue is a decimal string representing all delivered order totals, displayed in INR. This is demo order value. No money changes hands.
- sales contains seven UTC calendar days ending today, each with name (day and abbreviated month) and value (decimal string). Delivered orders are grouped by creation date because delivery timestamps are unavailable. Missing days are zero.
- inventory counts active products by Out (0), Low (1 to 5) and Healthy (6 or more). alerts lists at most ten lowest-stock active products at or below five units, ordered by quantity then ID with id, name and stock_quantity.

The dashboard separately loads the five newest orders from GET /orders/admin/all?page_size=5. Refresh requests both again.

