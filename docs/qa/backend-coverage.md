# Backend coverage | 12 December 2026

28 collected, 28 passed, 0 failed, 0 skipped. Runtime 152.20 seconds on Windows, Python 3.15.3, pytest 9.2.0. The backend-only run passed the 90% threshold with 846 of 876 statements (96.58%). The final run emitted no Starlette HTTPX deprecation warning.

| Module | Covered statements | Total | Rounded coverage |
|---|---:|---:|---:|
| Product service | 55 | 55 | 100% |
| Product repository | 33 | 33 | 100% |
| Inventory service | 27 | 27 | 100% |
| Order service | 114 | 126 | 90% |
| Auth service | 23 | 26 | 88% |
| Catalogue cache | 39 | 47 | 83% |
| Traffic middleware | 60 | 61 | 98% |

The initial 17-test rerun covered 94% overall and 76% of the product service. The 11 additional cases exercise expired and malformed claims, registration boundaries, error privacy, CORS, product lifecycle and archival, filtered pagination, price history, stock bounds, failure rollback and authentication throttling. Existing tests preserve the concurrency, ownership, caching, idempotency, order and analytics checks. The standalone new cases covered 98% of the product service. The combined suite covered all 55 statements.

Remaining gaps include rare order error paths, cache initialization and the duplicate registration race fallback. Cache tests use an in-memory substitute and injected connection failure. No live Redis server was used. The percentage measures executed statements, not every possible branch or concurrency schedule.

Original rows and counts matched across all six smartcommerce_test tables before and after the benchmark and suite. Development checks were read-only. Fingerprints of all original columns and rows matched across users, products, orders, inventory logs, order items and idempotency keys. Development stayed at 10c0a1010001 with 23 products. Row fingerprints do not include sequence positions.

Local output: backend/htmlcov/backend/index.html, backend/htmlcov/backend.json and backend/htmlcov/backend.xml.
