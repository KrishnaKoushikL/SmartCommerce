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

## 9.1 Architecture
Added browser routing, storefront and collapsible admin layouts, Axios, request states, notifications, shared controls, responsive CSS and providers. Installed playwright-core and Prettier as dev dependencies. VITE_API_URL defaults to the local API including /api/v1.

## 9.2 Authentication
9.1 Vite build passed (6.84s). Added customer registration, customer and admin sign-in, return routing, role guards, profile lookup and logout. JWT stays in memory, so refresh requires login. Expiry and authenticated 401 responses clear the session. Guest items merge into the customer's device-local cart at login.

## 9.3 Storefront
9.2 build passed. Added latest arrivals, catalogue, category API, search, pagination, product details, stock limits and original SVG illustrations with category fallbacks. Optional scripts/seed_catalogue.py defines 20 items in five categories, serializes runs with a transaction lock and skips existing names, including inactive ones. No development seed was run.

## 9.4 Checkout and orders
Storefront build passed. Added persistent carts, quantity controls, protected demo checkout, confirmation, history, tracking, profile and cancellation. A UUID and sorted product quantities persist per user before submitting. Retry reuses that key after ambiguous failures. A changed basket prompts order review. A synchronous lock blocks double clicks. Totals in the cart are estimates, final amounts come from the order API.

## 9.5 Administration
9.4 production build passed. Added admin overview, charts, low-stock links, recent orders, status transitions, product editing, archival, restock and audit table. API_DOCUMENTATION.md defines the live metrics. Order ID text search narrows the current page, status filtering applies across pages. Backend analytics test passed, regression run in progress.

## 9.6 Integration and handoff

### Local run

Use two PowerShell terminals from D:\SmartCommerce. The default backend uses the development environment. Browsing is read-only, but checkout, registration and admin actions persist data there. For a manual test session, set $env:APP_ENV = 'test' in the backend terminal before launching and use test accounts. Manual actions are not cleaned up by pytest.

~~~powershell
Set-Location backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
~~~

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

Visit http://127.0.0.1:5173 and /admin/login. No environment file changes are necessary. Keep any VITE_API_URL override pointed only at a trusted API because that origin receives login requests. The optional development seed was left unexecuted. The test browser creates its own data.

### Reproduce verification

Stop the two local servers first. Use a local Chrome installation and the default API origin for the browser run. The explicit browser harness starts the production preview and a loopback test API and closes them afterward. Run serially with no other test writers because the aggregate test measures before and after values.

~~~powershell
Set-Location frontend
npm.cmd run lint
npm.cmd run build
Set-Location ../backend
.\venv\Scripts\python.exe -m pytest --tb=no --cov=app
.\venv\Scripts\python.exe -m pytest tests/browser.py -s --tb=no
~~~

### Manual checks on test data

1. Browse, search and filter by category. Open a product, add it, refresh and adjust quantity. Register or sign in from checkout. Confirm the order total and stock decrease. Cancel and verify the original quantity returns.
2. Place a second order. In a separate browser profile sign in as an existing test administrator. Open Orders and confirm, ship and deliver that order. Reopen customer history and verify the timeline. Refresh Overview and verify delivered revenue.
3. Create a uniquely named test product with two units. Edit its price, add six units and filter Inventory logs by product ID. Expect initial stock and restock events. Archive only the disposable test product and verify it disappears from the active catalogue.
4. Check the layout at 390px and 1440px. Screenshots use temporary test products with unique suffixes and live test aggregates. See [store](docs/screenshots/store.png), [mobile](docs/screenshots/mobile.png), [admin](docs/screenshots/dashboard.png) and [mobile admin](docs/screenshots/admin-mobile.png).

### Evidence and scope

- Oxlint passed after two missing React keys were added. Vite production build passed in 471 ms. Main JS was 350.99 kB (114.22 kB gzip), lazy dashboard JS 418.78 kB (119.39 kB gzip).
- One explicit Playwright Chrome journey passed in 61.54s. It checked registration, sign-in, guest cart reload and merge, search, mobile shopping, a deliberately lost response after commit, key reuse on retry, a new key for a later purchase, stock changes, cancellation, profile, role checks, authentication failure, status progression, charts, product operations and inventory logs. An intermediate simulated 401 check timed out. The final check matches order list query strings, substitutes an invalid bearer credential and waits for FastAPI's 401. Chart animation was disabled after a screenshot captured incomplete bars.
- The browser test is separate from default discovery so the backend suite can run without Chrome. Coverage below excludes browser activity. The existing Starlette HTTPX deprecation warning remains.
- No real payments. Currency display assumes INR. Sessions end on refresh. Cart snapshots can go stale and are device-specific. Backend prices and stock are authoritative. Order details use product IDs because the existing order response has no historical product names. Order ID search is page-local. Other browsers, simultaneous checkout across tabs and sustained load remain unverified. Phase 10 tasks remain in the milestone plan.

### File inventory

- Updated backend/app/main.py, frontend/index.html, frontend/package.json, frontend/package-lock.json, frontend/src/{main.jsx,App.jsx,App.css,index.css} and PROJECT_PROGRESS.md.
- Created API_DOCUMENTATION.md, backend/app/routers/{analytics,catalogue}.py, backend/scripts/seed_catalogue.py, backend/tests/{test_analytics,browser}.py, frontend/tests/browser.mjs, frontend/src/{api,context}.js, frontend/src/{Auth,Layouts,Orders,Providers,Storefront,UI}.jsx, frontend/src/admin/{Dashboard,Management}.jsx, frontend/public/{audio,keyboard,mark,mouse}.svg and four PNGs under docs/screenshots.

Final backend verification passed all 13 tests (12 preserved and one new) in 99.69s, with 619 of 700 statements covered (88%) and 90% order service coverage. Both new endpoints were exercised. No migrations, development seeding, environment edits, external deployment or push. Phase 9 complete. Awaiting approval for Phase 10.
