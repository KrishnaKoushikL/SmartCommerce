# SmartCommerce testing

## Live demo smoke checks — 14 December 2026

Release 79f653c on [Vercel](https://smartcommerce-krishnakoushikl.vercel.app) and [Render](https://smartcommerce-api-1fm2.onrender.com/api/v1/health) used a separate Neon demo database. The following checks were deliberately small. They are separate from the 58 regression cases run against disposable fixtures.

| Area | Observed result |
|---|---|
| API and transport | HTTPS liveness and readiness returned 200. The catalogue initially returned 20 products in five categories with 240 units. HSTS was present. |
| Browser access | The Vercel origin passed preflight with authorization and idempotency headers. A foreign origin received 400 without an allow-origin header. Anonymous admin access returned 401, a customer received 403, disabled API docs returned 404 and an invalid page size returned 422. |
| Storefront | Chrome rendered desktop and mobile views, loaded product images and displayed the no-payments notice. CSP, frame denial and nosniff were present. Pagination, search by name, category filtering and direct refresh on a product and a paged listing worked. |
| Customer | A synthetic customer registered, retained the cart across refresh, checked out and signed in again. Replaying the same request key returned the same order. The selected SKU went from 12 to 11 units. Cancellation restored it to 12 and the order history showed one cancelled order for that shopper. |
| Administrator | Private sign-in and profile calls returned 200. The dashboard loaded analytics and recent orders. Creating one synthetic product returned 201. Restocking from two to three units succeeded. The item was archived and its initial stock and restock entries were visible in the filtered audit view. |

The public JavaScript entry bundle contained the intended HTTPS API base. A pattern check found no database URLs, Neon hostnames, JWT signing configuration or private key markers in that bundle. Vercel returned the SPA shell for /shop, /orders/1 and /admin/login.

No load or concurrency tests ran on the live service. Synthetic history remains in the demo. Other visitors can change live totals. For reproducible measurements use the isolated test setup below.

## Latest local run — 14 December 2026

On Windows with Python 3.15.3 and Node v27.0.0-alpha.0.3.0 the disposable backend passed 41/41 in 10.84 s at 96.30% statement coverage. Chrome, Firefox and WebKit passed 3/3 in 62.56 s. Vitest passed 14/14 in 26.42 s at 76.20% statement coverage. No cases skipped. The separate simulated Vercel smoke check passed. The [Ubuntu run](https://github.com/KrishnaKoushikL/SmartCommerce/actions/runs/49217194606) used Python 3.14 and Node 24. It passed 41 backend tests in 5.60 s, 14 component tests and all three browser journeys in 45.41 s for the browser suite. Coverage matched the local run. Sequential browser servers enable SO_REUSEADDR on POSIX to rebind after TCP shutdown while retaining the fixed loopback port. For a fresh setup copy backend/.env.test.example to backend/.env.test only if missing and supply an independent test secret and smartcommerce_test URL.

## Phase 12 additions

See [DOCKER.md](DOCKER.md) for the Compose and GitHub Actions checks. The native Windows rehearsal can run the backend and browsers on the same fresh disposable cluster with `python -m scripts.verify_disposable --backend --browser` from backend after the setup steps below. This runs the downgrade checks only inside the newly created cluster. The helper verifies that all six domain tables are empty after fixture cleanup. The backend test client has a distinct simulated address per test so rapid local runs cannot exhaust a different test's authentication quota. Throttle tests still send repeated requests from one address.

Run from D:\SmartCommerce on Windows in a separate PowerShell terminal. The commands assume the existing backend virtual environment and protected .env.test file. Test names are unique. Do not run parallel suites or other writers against the same test database because analytics assertions compare aggregate deltas.

## Results and evidence

Final Phase 11 verification on 12 December 2026 passed all 45 cases (28 backend, 14 React and 3 browser), with zero failures or skips. The disposable migration check is separate. Backend statement coverage reached 96.58% and frontend 76.20%.

See [backend coverage](docs/qa/backend-coverage.md), [frontend coverage](docs/qa/frontend-coverage.md), [browser workflows](docs/qa/browser.md), [security](docs/qa/security.md), [dependencies and build](docs/qa/dependencies.md), [performance](docs/qa/performance.md) and [migration checks](docs/qa/migrations.md). Generated HTML, JUnit and coverage JSON are ignored locally. Each report describes the environment and limits of its measurements.

## Backend and performance

~~~powershell
Set-Location backend
$env:APP_ENV = 'test'
.\venv\Scripts\python.exe -m pip install -r requirements-qa.txt
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m pip_audit --local
.\venv\Scripts\python.exe -m ruff check app tests scripts migrations/env.py
.\venv\Scripts\python.exe -m alembic check
.\venv\Scripts\python.exe -m scripts.benchmark
.\venv\Scripts\python.exe -m pytest --tb=no --cov=app --cov-report=term-missing --cov-report=html:htmlcov/backend --cov-report=json:htmlcov/backend.json --cov-fail-under=90 --junitxml=htmlcov/backend.xml
Set-Location ..
~~~

The existing test database is already at head. For a newly provisioned empty test database only, use the test environment and run Alembic upgrade head first. The configured name and actual connection must both be smartcommerce_test. Tests issue independent committed requests to exercise PostgreSQL locks and clean up only their UUID-tagged users and products. Abrupt process termination can leave test fixtures behind. Avoid printing headers, environment files or failure locals.

## Frontend

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd audit
npm.cmd run test:coverage
npm.cmd run build
.\node_modules\.bin\playwright-core.cmd install firefox webkit
$env:VITE_API_URL = 'https://example.onrender.com/api/v1'
npm.cmd run build -- --mode vercel --outDir dist/vercel-check
node tests/vercel.mjs
Set-Location ..
~~~

Component tests use a local Axios adapter. Run the Vercel check in a disposable shell. It launches installed Chrome with intercepted requests, exercises the built bundle and admin deep link under the configured CSP and verifies a request to the synthetic Render API. Hosted routing still needs verification.

The normal build clears dist. Previously a missing dist/test produced an empty HTTP 404 even with a listening preview server. The module fixture in tests/browser.py now builds dist/test once per invocation with test mode and a child-only VITE_API_URL of http://127.0.0.1:18000/api/v1. No manual test build is required. Avoid concurrent builds during this suite. The strict preview on http://127.0.0.1:15173/ must return the React root, and /api/v1/ready must return 200 with that origin allowed before each browser starts. Intentional aborted requests exercise retry handling. Screenshots go to frontend/dist/browser until the next normal build.

## Disposable database and real browsers

Requires installed Chrome, Playwright Firefox and WebKit, free loopback ports 15173 and 18000, and a Windows x64 PostgreSQL package. The following command performs destructive downgrade checks **only inside its own new temporary cluster**. It does not accept a target connection string. Run it only when authorized to create and discard that cluster.

~~~powershell
npm.cmd install --prefix backend/venv/qa-pg @embedded-postgres/windows-x64@17.12.0-beta.19 --ignore-scripts --no-audit --no-fund
Set-Location backend
.\venv\Scripts\python.exe -m scripts.verify_disposable --browser
~~~

Omit --browser for migration verification alone. For a separate browser run on the existing test database use .\venv\Scripts\python.exe -m pytest tests/browser.py --tb=no from backend. Browser tests are explicit so default pytest discovery does not start GUI engines. All test API credentials stay inside the harness. Playwright blocks page requests outside the two local origins.

## Manual checks

- Use the test backend and a separate browser profile. Tab through the store, sign-in page and product controls. Check focus, zoom and scrolling at narrow widths. Confirm a search with no matches shows the empty state.
- Add an item, refresh the guest cart, then sign in. Change its price from a separate admin session. Open checkout, review the correction and confirm the new price before submitting.
- Cancel a pending order and check that inventory returns once. On another order confirm, ship and deliver. Verify that an archived product still has a historical name and price in the order.
- Check that a customer cannot navigate to the admin dashboard. A rejected registration should show validation feedback without returning raw password values.
- Inspect the admin chart alternatives with a screen reader and test actual touch devices when available. Automated viewport checks cover only a subset of accessibility.
