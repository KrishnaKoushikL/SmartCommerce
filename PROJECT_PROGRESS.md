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

## Phase 10 | Baseline
Branch feature/complete-smartcommerce. Preserving the existing seed and image changes. scripts/benchmark.py uses one checked test session, 12 disposable products and single-line orders, page size 10, one warmup and seven timed reads per service. Rollback discards benchmark rows. Counts exclude setup, API authentication, pool checkout and rendering.

Baseline on revision 3e4284335145 measured 12 statements and 1640.2 ms median for orders, 2 statements and 203.1 ms for catalogue. Added Alembic 10c0a1010001. SKUs derive from immutable product IDs. Existing line names use migration-time names because earlier renames cannot be reconstructed. Retain existing indexes until representative production plans justify removal.

### Query milestone
Test migration passed. First post-migration run measured 2 order statements (205.0 ms median) and 1 catalogue statement (107.0 ms). A window total shares the page query, with one count fallback for empty non-first pages. Order lines load in one bounded IN query. New indexes cover user/ID, status/ID and active lower(category)/ID. Search filters precede pagination and retain user scope. Added optional 30-second page caching, per-process request limits, structured request events and bounded pool checkout.

### Cart and integration milestone
Added live batch cart validation and optional expected_price revalidation while locked. An unresolved retry bypasses the preview and preserves the original request. Customer and admin order search is server-side by ID or snapshot name. Browser harness uses test-only ports 15173 and 18000. Lint and production builds passed, as did three targeted idempotency and rollback tests. Development migration approved only after successful checks. Added cache, rate limiting, snapshot, cart and bounded purchase tests.

### Regression and migration rehearsal
17 backend tests passed in 204.86s with 94% statement coverage (814/865) and order service 90%. Chrome journey passed in 52.98s. One Starlette HTTPX deprecation warning persists. Oxlint passed. Production Vite build 521ms, isolated browser build 402ms. Four workers placed eight single-unit requests against three units in 5.22s. Exactly three 201s and five expected 409s, final stock zero and audit deltas verified. Median request 2123.5ms, maximum 4081.6ms, including database network latency. This measures bounded contention, not sustained capacity.

Alembic check and pip check passed. A transactional schema rehearsal on smartcommerce_test migrated an archived item with a duplicate product name, verified row digests and distinct SKUs, then rolled back. Cache tests used a memory double and a real Redis client connection refusal on loopback. No live Redis performance claim. Production-like queue saturation was not measured. Current pool defaults remain unchanged apart from a bounded 10s acquisition timeout.


### Phase 10 complete

After all checks passed, applied the separately approved migration to neondb. Confirmed current_database() and the starting revision before DDL. Transactional comparison and post-commit verification preserved original values in all six tables. Revision 10c0a1010001 has 23 active products with distinct SKUs, 585 units and three original Wireless Mouse records. Two orders, four lines, two users, 30 inventory logs and two request keys preserved. Older order names reflect the migration date. No automated test or benchmark ran on development.

| Service page | Baseline SQL | Final SQL | Baseline median | Final median | Reduction |
|---|---:|---:|---:|---:|---:|
| Customer orders | 12 | 2 | 1640.2 ms | 229.9 ms | 86.0% |
| Catalogue by category | 2 | 1 | 203.1 ms | 105.0 ms | 48.3% |

Final uncached reads in ms (seven observations after warmup):
- Orders 382.8, 229.9, 204.2, 206.1, 472.1, 140.6, 310.6.
- Catalogue 204.2, 99.1, 105.0, 98.7, 178.7, 128.2, 102.8.

These small service-level runs include database network round trips. They do not isolate the effect of any individual index. Case-insensitive substring search and large offset pages may still need work at scale. Redis remains optional and rate limits are per process. See API_DOCUMENTATION.md for all Phase 10 contracts and configuration.

### Current verification commands (supersede Phase 9 browser ports)

Use a separate PowerShell terminal from the repository root. Browser tests now use dedicated loopback ports 15173 and 18000 and write captures under ignored frontend/dist/browser. Test configuration is process-local.

~~~powershell
Set-Location frontend
npm.cmd run lint
npm.cmd run build
$env:VITE_API_URL = 'http://127.0.0.1:18000/api/v1'
npm.cmd run build -- --outDir dist/test
Set-Location ../backend
$env:APP_ENV = 'test'
.\venv\Scripts\python.exe -m alembic upgrade head
.\venv\Scripts\python.exe -m alembic check
.\venv\Scripts\python.exe -m scripts.benchmark
.\venv\Scripts\python.exe -m pytest --cov=app --tb=no
.\venv\Scripts\python.exe -m pytest tests/browser.py --tb=no
~~~

Manual review on test data: search the catalogue by SKU and compare the details view. Change a price before checkout and review the updated cart. Rename a purchased test product and find the original name in order history. Verify the scoped customer results and admin search. Reopen a cancelled order and confirm stock was restored once.

Phase 11 has not started.

## Phase 11 baseline and 11.1
Both database revisions were 10c0a1010001. Fingerprinted development tables in a read-only transaction. Phase 10 rerun passed 17 tests in 148.40s at 94% coverage, product service 76%. Order and catalogue medians 188.1 and 70.5 ms (2 and 1 queries). Added API regression tests for auth claims, duplicate registration, product CRUD and history, invalid stock, failure rollback, headers, rate limiting and CORS. Reproduced raw rejected password echo locally. Filtered validation errors to field, type and message. Added response protections and Starlette's preferred HTTPX2 test transport.

11.1 verification passed 11 new cases in 39.43s. Product-service coverage was 54/55 statements (98%) and the previous HTTPX transport warning disappeared. Added 14 React cases with Axios adapter isolation, including session expiry, role guards, cart persistence, order key replay, inventory and admin UI.

### 11.2
14/14 React tests passed. V8 coverage 76.13% statements and 77.66% branches. The initial dashboard case timed out loading the chart library in jsdom. Isolated the renderer in component tests and left real chart rendering to Playwright. Expanded the browser harness for three engines, tablet layout, keyboard focus, retry after catalogue network loss, double submission and status rejection.

### 11.3 Browser verification
Three production-preview journeys passed in 127.82s with Chrome, Firefox and WebKit on Windows. Each checked keyboard focus, desktop, tablet and mobile overflow, catalogue failure recovery, double-click suppression, lost response replay, stock, order tracking, admin workflow, invalid transitions and authorization. Each browser had its own temporary records. New screenshots under ignored frontend/dist/browser.

### 11.4 Security
Reviewed local code and isolated tests against OWASP guidance. Removed raw validation inputs, rejected extra registration fields, added API no-store and anti-framing protections and confirmed redacted request events. No external targets tested. Detailed findings in docs/qa/security.md.

### 11.5 Database
Disposable Windows PostgreSQL 17 passed fresh init, upgrade, snapshot backfill, uniqueness, constraints, savepoint rollback, downgrade and reinitialization. First guard rejected a CIDR-formatted server IP. Normalized with PostgreSQL host() and retained server, name and directory checks. Only the new disposable cluster was downgraded and cleaned up. No persistent database downgrade.

### 11.6 Quality
Added pinned HTTPX2 test transport and QA tools. Fixed Ruff exception chaining and strict zip findings. Verified no known advisories through pip-audit and npm audit. Retain HTTPX for existing consumers. Added focus styling, chart data alternatives and local frontend response headers. Final verification follows.

### 11.7 Final QA | 12 December 2026
45 collected, 45 passed, zero failed and zero skipped. Backend 28/28 in 152.20s, statements 846/876 (96.58%), product service 100%. React 14/14 in 3.49s, 76.20% statements. Chrome, Firefox and WebKit 3/3 in 44.01s on a new disposable cluster. Separate fresh init and downgrade check passed. No leftover disposable browser rows. Original test rows and development fingerprints matched. Production build 379ms. Final benchmark medians 145.5ms orders and 65.6ms catalogue with unchanged query counts. See [TESTING.md](TESTING.md) and the seven reports in docs/qa.

Phase 11 file inventory relative to the existing Phase 10 working tree:
- New backend requirements-qa.txt, ruff.toml, tests/test_qa.py and scripts/verify_disposable.py. Updated requirements.txt, app/main.py, app/traffic.py, app/dependencies.py, app/models/__init__.py, app/schemas/user.py, app/services/auth_service.py, migrations/env.py, scripts/benchmark.py, tests/browser.py and tests/test_phase10.py.
- New frontend tests/app.test.jsx and vitest.config.js. Updated frontend package.json, package-lock.json, tests/browser.mjs, src/admin/Dashboard.jsx, src/index.css and vite.config.js.
- Created TESTING.md and docs/qa reports and updated PROJECT_PROGRESS.md. Coverage HTML and JSON, browser screenshots and JUnit XML live in ignored report directories.

No environment file changes, development migrations, deployment or push. Phase 12 has not started.

## Phase 12 | Docker and CI | 12 December 2026

Local implementation on feature/complete-smartcommerce. Added backend and frontend Dockerfiles with restricted build contexts and non-root runtime users. The default Compose file runs PostgreSQL 17, one-shot Alembic migration, FastAPI and a same-origin Nginx SPA proxy. Only the web port binds to loopback. The Redis override adds an optional private bounded cache. No development data or secrets are copied.

Created compose.yaml, compose.redis.yaml, .env.compose.example, backend/.env.example, backend/.env.test.example, frontend/.env.example, Dockerfile and .dockerignore in both application directories, frontend/nginx.conf, scripts/init_compose.py, scripts/check_stack.py, .github/workflows/ci.yml and DOCKER.md. Updated .gitignore, backend/tests/conftest.py, backend/scripts/verify_disposable.py, TESTING.md and this file. Earlier Phase 10 and 11 working-tree changes remain in place.

The application workflow job uses a new PostgreSQL smartcommerce_test on runner loopback, generated secrets, Python lint and package audit, Alembic, a 90% backend gate, frontend lint, audit, Vitest, builds and three browser runs. The container job uses its own ephemeral test database and checks proxy routes, Redis key population and fallback after stopping Redis. No workflow publishes or deploys.

### Verification

- Compose v5.8.1 config passed both base and Redis configurations. Checked the service graph, loopback port exposure, database target and required credentials. The initializer refused to overwrite its temporary example. No actual .env.compose was created in the project.
- Hadolint 2.16.1, actionlint 1.7.12, Ruff and Oxlint passed. Linux Python 3.14 binary dependency resolution passed a pip dry run. Native frontend build with VITE_API_URL=/api/v1 passed in 400 ms. React tests passed 14/14 at 76.20% statements.
- A fast backend run exposed cross-test rate limiting (17 passed, 2 failed, 9 setup errors). Requests from unrelated tests had shared one simulated address. Isolated the client identity per test without changing production limits. Same-client rate-limit tests remain active.
- Backend rerun on smartcommerce_test passed 28/28 in 139.56s at 96.58%. Fresh Windows PostgreSQL rehearsal passed the same 28 cases in 8.69s and 3/3 browser journeys in 43.51s. No duplicate counting across repeated runs. All 45 distinct tests passed. Fresh initialization, downgrade, re-upgrade and zero leftover rows in all six tables verified only on the disposable cluster.
- No Docker Engine, Docker Desktop, Podman or installed WSL distribution was available. Image builds, runtime Nginx proxy and Redis smoke checks await a Linux container engine. The hosted workflow was linted but has not executed. No system virtualization settings changed.

See [DOCKER.md](DOCKER.md) for PowerShell commands and manual smoke verification and [TESTING.md](TESTING.md) for test reproduction. No environment files overwritten, no development migrations, push or deployment. Stopped before Phase 13.

## Phase 13 — local deployment preparation, 14 December 2026

Prepared render.yaml, frontend/vercel.json, production environment examples and [deployment instructions](DEPLOYMENT.md). Production requires the isolated smartcommerce_demo database, verified Neon TLS, strong independent signing key, exact HTTPS Vercel origin and a Render HTTPS API base. The API gates startup on the schema revision and exposes separate liveness and readiness endpoints. Optional cache remains off. Added Linux CI health, migration, connectivity and fallback checks. Existing Dockerfiles and Compose configurations retained.

### Browser failure resolved

The manual run had 41 backend passes and three browser failures. Before repair both loopback ports were free and dist contained default and Vercel outputs but no test index. The Vite preview reproduced HTTP 404 with an empty body at the root. The standard build clears dist and the old harness assumed an earlier manual test build survived. Chrome rejected navigation and the other engines waited on an empty page. The exact earlier command that removed the bundle is unknown.

backend/tests/browser.py now builds dist/test once per module with an explicit loopback API. frontend/tests/browser.mjs checks root HTML, HTTP status, readiness and test CORS and reports browser errors and failed request paths. CI delegates the build to pytest. No timeouts relaxed, browser skips or security exceptions. The same Python 3.15.3 and Node v27.0.0-alpha.0.3.0 now pass locally.

| Local check | Result |
|---|---|
| Backend pytest | 41/41 in 10.84 s, 96.30% statements, 90% gate passed |
| Vitest | 14/14 in 26.42 s, 76.20% statements, 77.30% branches |
| Chrome, Firefox, WebKit | 3/3 in 62.56 s, including initial fresh test build |
| Disposable smartcommerce_test | Fresh install, backfill, history, uniqueness, constraints, savepoints, downgrade, re-upgrade, schema drift and fixture cleanup passed |
| Vite | Default 441 ms, Vercel 389 ms. Missing, HTTP and query-bearing API values rejected |
| Provider configuration | Both instances passed direct JSON Schema validation. Vercel schema self-validation separately failed on an unrelated queue definition. Local Chrome simulation in frontend/tests/vercel.mjs passed with intercepted traffic. Mocked production startup, failure gate, HSTS, docs suppression and probes passed |
| Lint and audits | Ruff, Oxlint, pip check, pip-audit and npm audit passed with zero known dependency advisories reported |
| Containers and CI | Hadolint, both Compose config checks and actionlint passed. GitHub API returned matching release SHAs for checkout v7.0.1, setup-python v7.1.0, setup-node v7.2.0 and upload-artifact v7.0.2 |

58 distinct regression cases passed. The extra configuration simulations are separate. No hosted CI, Docker runtime, live Redis or hosted platform verification yet. Windows unchanged. Production creation, migration and deployment await approval. No provider resources activated, no cloud database or credential edits, no Git push. Published free quotas are documented in DEPLOYMENT.md. Account headroom remains unverified.

## Phase 14 — local portfolio handoff

Added [README](README.md), [architecture](ARCHITECTURE.md), AGENTS.md and Chrome captures of synthetic storefront and dashboard journeys. Updated TESTING.md, DOCKER.md and API_DOCUMENTATION.md. Diagrams cover the planned demo, local Compose, relational schema and checkout. Prior service measurements are labeled separately from hosted performance.

On feature/complete-smartcommerce the index is empty. Existing work remains unstaged. Reviewed tracked and untracked filenames, common credential patterns in working text and all four reachable Git commits including messages. Matches were templates, variable references and synthetic test data. Confirmed ignore rules for real dotenv files, virtual environments, dependencies, dist, coverage, temporary PostgreSQL data and logs. This heuristic review cannot rule out arbitrary secrets or sensitive image content. Review the exact staged snapshot and screenshots again before approving publication.

### Pre-commit review

Reviewed the proposed 85-file change using a temporary index and separate object directory under the ignored backend venv. Corrected an extra blank line in backend/tests/test_phase10.py. Ruff and the complete candidate whitespace check passed. Reviewed all six screenshot previews, including the two new binary files. No apparent personal credentials in those previews, excluded paths in the 164-file snapshot or common provider token signatures in the patch. The real index remains empty. Repeat checks if the proposed content changes. No commit, push or deployment.

## GitHub publication and hosted verification

Published the reviewed f1f862d snapshot to [KrishnaKoushikL/SmartCommerce](https://github.com/KrishnaKoushikL/SmartCommerce) after checking the public owner, empty remote, clean local tree, matching tree hash and sensitive-file patterns across history. No live credentials were identified by those checks.

- [Initial feature run](https://github.com/KrishnaKoushikL/SmartCommerce/actions/runs/49216868365) passed the container job. Chrome passed, then Linux refused the next two binds to port 18000 with errno 98. Commit cbc65a6 enables SO_REUSEADDR before binding the POSIX test socket. The loopback address, fixed port, timeouts, assertions and browser matrix are unchanged.
- [Feature rerun](https://github.com/KrishnaKoushikL/SmartCommerce/actions/runs/49217194606) passed both Ubuntu jobs at cbc65a6. Logs confirm 41 backend cases in 5.60 s with 96.30% statement coverage, 14 frontend cases with 76.20%, and Chrome, Firefox and WebKit in 45.41 s. Python and npm audits reported no known vulnerabilities.
- Fast-forwarded main from bf4c4ca to cbc65a6 and pushed without rewriting history. The [main workflow](https://github.com/KrishnaKoushikL/SmartCommerce/actions/runs/49217661338) passed both jobs. GitHub and remote HEAD now default to main.
- Linux built the API, migration and web images. PostgreSQL initialization, migration exit status, schema drift, service health, Nginx deep links, readiness, catalogue and unauthorized admin checks passed. Runner logs showed Redis catalogue keys and a second successful smoke test after Redis stopped. Local Windows container execution remains pending.
- GitHub rendered the README and both embedded screenshots in Chrome. All four Mermaid diagrams rendered as SVG in the architecture page. All six screenshot blobs matched local Git objects and the eight root Markdown documents returned rendered headings.

No production database, provider deployment, payment or Windows installation was performed. The next approval gate covers demo provisioning and cloud deployment as described in [DEPLOYMENT.md](DEPLOYMENT.md).

## Public demonstration — 14 December 2026

Released main revision 79f653c to the [Vercel storefront](https://smartcommerce-krishnakoushikl.vercel.app) and [Render backend](https://smartcommerce-api-1fm2.onrender.com/api/v1/health). The public GitHub repository About URL matches the production storefront.

- Created an empty smartcommerce_demo database in the existing Neon Free project. Kept development and automated testing separate. Verified the target and applied migrations through 10c0a1010001 under a dedicated non-login owner. The drift check passed. A restricted runtime login uses verified TLS. Seeded 20 products with distinct SKUs and initial stock entries across five categories. No customer records were copied.
- Render initially rejected a malformed database setting and later failed its database check. Re-entered the restricted URL and set the certificate bundle explicitly while retaining hostname verification. Both health endpoints passed. Redis remains disabled.
- Connected GitHub to Vercel after the first build request failed at Git metadata lookup. Deployed the frontend directory from main in Vite production mode using only the public API base as an application variable. Verified the assigned origin, SPA navigation, security headers and CORS.
- Completed the bounded [hosted checks](TESTING.md), including customer checkout replay, cancellation, stock restoration, administrator analytics, restocking and archiving an isolated item. Added live desktop and mobile storefront captures. Earlier service benchmarks remain controlled test measurements.

The deployment uses the owner-confirmed free plans. No paid add-ons, paid trials or payment methods were activated during setup. See [operations and recovery](DEPLOYMENT.md) for quota checks and redeployment.

The [portfolio CI run](https://github.com/KrishnaKoushikL/SmartCommerce/actions/runs/49229371930) passed container verification but reported a failed favicon request in the local Vercel simulation. The browser check now leaves the homepage open, confirms the catalogue response rendered and the favicon decoded, and opens the admin deep link in a second tab. Both tabs report failures to the same assertion. Five consecutive local runs passed. The deployed application code is unchanged.
