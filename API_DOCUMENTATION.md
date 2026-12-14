# SmartCommerce API

| GET endpoint | Success | Failure and use |
|---|---|---|
| /api/v1/health | 200 with status healthy | Process liveness only. Render polls this without waking Neon. |
| /api/v1/ready | 200 with status ready | 503 with a generic detail for database outage or revision mismatch. Uncached and rate limited. |

Production checks the demo database and Alembic head during startup. Interactive docs and OpenAPI are disabled there. Browser requests use a single configured HTTPS Vercel origin and bearer authorization. Preflights permit GET, POST, PATCH and DELETE with Authorization, Content-Type and Idempotency-Key. X-Request-ID and Retry-After are exposed for diagnosis and 429 handling.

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

## Phase 10 API updates

- GET /products and GET /products/{id} return sku, a database-generated unique string such as SC-42. GET /products?search=SC-42 includes exact SKU matches and existing name or description matches. SKU is read-only.
- GET /orders and GET /orders/admin/all accept search up to 150 characters, combined with status, page and page_size. Search matches an exact numeric order ID (optional leading #) or a case-insensitive literal substring of a product name captured on a line. Filters apply before pagination. Customer visibility remains scoped to the authenticated account. Order items now return product_name even after archival. Pre-migration items use the name at migration time.
- POST /cart/validate is public and takes the same items as POST /orders. It checks up to 100 distinct active products in one uncached query, without reserving inventory. A response includes valid and items with id, issue, stock_quantity and price. A null issue means no change. Unavailable, Insufficient stock and Price changed require review. Invalid quantities or duplicate IDs return 422.
- Optional expected_price on each order line is a decimal value used only as a precondition. The order service calculates the total using database prices. Price or availability conflicts return 409 or 404. Existing idempotency keys replay before validation. Retrying must send the original payload, including any price preconditions.

Example preview or order payload

~~~json
{"items":[{"product_id":42,"quantity":2,"expected_price":"999.00"}]}
~~~

### Runtime options

- REDIS_URL is optional. Unset means direct SQL. Only public catalogue list responses are cached, with a 30-second TTL. Successful product, restock and order mutations rotate a shared cache generation after commit. Direct database writes or unavailable Redis during invalidation can leave list pages stale until expiry. Detail reads, cart validation, stock locks and analytics bypass the cache. Tests ignore configured Redis connections.
- AUTH_RPM defaults to 30 shared across login and registration and API_RPM defaults to 240 for other routes. The sliding window is per client address per process, bounded to 4096 buckets. OPTIONS and health are exempt. Excess requests receive 429 with Retry-After in seconds. Multiple workers need a shared limiter for a global limit. Configure trusted proxy handling before deployment.
- X-Request-ID identifies JSON request events with method, matched path template, status and elapsed milliseconds. The application logger omits query strings, bodies and credentials. Server access logs have separate settings.
- POOL_SIZE defaults to 3 and POOL_OVERFLOW to 2. Each worker can use five connections at peak. POOL_TIMEOUT bounds checkout waits at 10 seconds. Pre-ping and 300-second recycling remain enabled.
