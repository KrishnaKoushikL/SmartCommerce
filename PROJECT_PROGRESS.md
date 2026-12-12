# SmartCommerce implementation record

## Audit and milestone plan | 12 December 2026

Branch feature/complete-smartcommerce started clean. Reviewed tracked source, migration, scripts, dependency manifests, tests and UI. Both local environment files exist and are ignored. pip check and npm.cmd ls --depth=0 found no dependency conflicts or missing direct frontend packages.

The FastAPI routes, services and repositories implement registration, Argon2 through pwdlib, signed JWTs, database role checks, product CRUD with soft deletion, search and pagination, restock and inventory history. The initial Alembic migration defines six domain tables with constraints. Orders use decimal prices, sorted product locks, a per-user unique request key and a normalized request hash. Cancellation locks the order before restoring stock. Source review alone cannot establish runtime behavior.

Baseline has four smoke tests and one overselling test. Four test modules are empty. Committed fixtures lack cleanup. Order listing queries items per order. Login lacks throttling, health checks only process availability and CORS is local. React renders a single health indicator with a hardcoded localhost URL. Dashboard aggregates, UI tests, containers, CI and deployment configuration are absent.

Stop for approval after each phase.

- 8.7 Run the two-customer race with scoped cleanup. Then test retry conflicts, injected rollback, cancellation, isolation, authorization and audit balances. Require a passing full backend run.
- 9 Build customer and admin routes, demo checkout and live aggregate APIs. Check role boundaries, responsive states and production build.
- 10 Measure query counts and latency, batch order items, review indexes and pool, add logging, throttling, optional cache with invalidation and fallback, safe SKU migration and optional seed data. Compare against baseline.
- 11 Expand unit, integration, component and browser tests. Report coverage, validation, lint, build and dependency checks.
- 12 Add Docker, Compose, placeholder environments and CI with disposable smartcommerce_test PostgreSQL. Exercise clean migrations and builds.
- 13 Recheck free tiers and document HTTPS, secrets, CORS, migrations and health checks. Obtain separate approval before account changes or deployment.
- 14 Publish local README, diagrams, screenshots, AGENTS, API, architecture, deployment and testing guides. Verify instructions and include live links only if deployed. No push without approval.

## Phase 8 complete | 12 December 2026

Created PROJECT_PROGRESS.md and backend/tests/helpers.py. Modified backend/tests/conftest.py, test_concurrency.py, test_idempotency.py, test_transactions.py, test_cancellation.py and test_order_security.py. No changes to business logic, migrations, environment files or frontend.

The test configuration checks the database URL and the session fixture checks current_database() before testing. Teardown checks the connected database again in the cleanup transaction. UUID emails and product names scope removal of dependent rows in foreign-key order. Assertions check that fixture users and products are gone. Abrupt process termination can bypass teardown. Older records are outside the cleanup scope.

Two independent clients synchronize at a barrier. With 10 units and requests for 7 and 6, one returned 201 and one returned 409. Ordered row locks serialize competing updates. The unique user/key pair lets a retry retrieve the original order even after stock reaches zero. Reordered items produce the same hash, changed quantities conflict and different customers may use the same key. The rollback test raises after flushing the key link, checks persisted state from fresh sessions and successfully retries. Concurrent cancellation and a later retry restored stock once. Audit checks covered opening stock, restock, purchase and reversal. Tests also exercised ownership, invalid credentials, role restrictions, rejected payloads, multi-item pricing and shipment rules.

### Verification

Audit commands included git branch --show-current, git ls-files, rg --files, Get-Content, git check-ignore, git status --short, backend and frontend dependency checks. PowerShell and Python wrote the fixtures and tests. git diff --check reported only Windows line-ending warnings. The first combined command returned no result, so the race was rerun separately.

Run from the repository root in PowerShell with the existing test configuration. The suite commits temporary test records and removes its own fixtures.

~~~powershell
Set-Location backend
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m pytest tests/test_concurrency.py --tb=no
.\venv\Scripts\python.exe -m pytest --tb=no --cov=app
~~~

Standalone race passed in 14.25 seconds. Full suite exited 0 with 12 passed in 98.02 seconds. Statement coverage was 88% (586 of 667), including 90% for order_service. One Starlette warning concerns deprecated HTTPX TestClient integration. Review compatibility in Phase 11. For manual inspection add -s to the standalone test and compare expected and actual stock (3 or 4). Check for teardown errors.

These are two-client integration checks. Sustained load, fresh migration replay, product filtering, pagination, editing and soft deletion still need separate verification. Product service coverage was 39%. No production performance claims. Awaiting approval for Phase 9.
