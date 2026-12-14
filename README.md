# SmartCommerce

[Open the live store](https://smartcommerce-krishnakoushikl.vercel.app) ? [Catalogue API](https://smartcommerce-api-1fm2.onrender.com/api/v1/products) ? [API health](https://smartcommerce-api-1fm2.onrender.com/api/v1/health)

A full-stack demonstration storefront with inventory management and an administrator console. Checkout records a simulated order without taking payment. [GitHub Actions](https://github.com/KrishnaKoushikL/SmartCommerce/actions/workflows/ci.yml) verifies the application and Docker stack on Ubuntu. The frontend runs on Vercel and the API runs on Render with Neon PostgreSQL. The first catalogue request after inactivity can take about a minute. Use synthetic details and a unique demo password.

![Live desktop storefront with the demonstration catalogue](docs/screenshots/live-store.png)

## What it does

- Customers browse and filter products, manage a persistent cart, validate prices and stock, place orders, follow status and cancel eligible orders.
- Administrators manage products and inventory, review audit entries, search orders and update fulfillment through validated transitions.
- PostgreSQL row locks protect the last unit in stock. A per-customer idempotency key lets a browser retry checkout after a lost response. Historical order lines retain the purchase price and product name.

![Admin dashboard after synthetic checkout and fulfillment](docs/screenshots/chrome-dashboard.png)

The desktop storefront above and [mobile storefront](docs/screenshots/live-mobile.png) were captured on the live site. The admin image and [mobile dashboard](docs/screenshots/admin-mobile.png) use local disposable fixtures. See [live verification](TESTING.md) for the tested flows.

## Run locally

Use Python 3.14 and Node 24 to match CI, plus PostgreSQL 17. Start from the repository root in PowerShell. For an existing installation keep the current environment files and venv.

```powershell
Set-Location backend
if (!(Test-Path venv)) { py -3.14 -m venv venv }
.\venv\Scripts\python.exe -m pip install -r requirements-qa.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

For a new setup provision an empty local smartcommerce_local database. Configure its psycopg URL and an independent random signing key in backend/.env. Keep these values private. Only for that new local database, after checking the target, run `.\venv\Scripts\python.exe -m alembic upgrade head`. For an existing migrated development database use the current settings. Never point automated tests at development.

```powershell
$env:APP_ENV = 'development'
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal from the repository root run the following on a fresh checkout. Existing installations can skip npm ci when dependencies match the lockfile.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [the storefront](http://127.0.0.1:5173/) and [local API docs](http://127.0.0.1:8000/docs). The frontend defaults to the local API. On a new private local database, create an administrator with `python -m scripts.create_admin` from the activated backend venv and add products via /admin. Redis is optional.

## Engineering and results

React, React Router, Vite, Tailwind, Axios and Recharts serve the UI. FastAPI uses Pydantic, SQLAlchemy, psycopg, PostgreSQL and Alembic. Tests use pytest, Vitest, Testing Library and Playwright.

| Controlled Phase 10 service call | SQL statements | Median before → after | Reduction |
|---|---|---|---|
| Order history | 12 → 2 | 1640.2 → 229.9 ms | 86.0% |
| Catalogue | 2 → 1 | 203.1 → 105.0 ms | 48.3% |

These are test database measurements without browser rendering or a production traffic mix. Network latency varies. See [measurement history](PROJECT_PROGRESS.md) and the [follow-up benchmark](docs/qa/performance.md).

Local verification on 14 December passed 41 backend, 14 component and 3 browser tests. Statement coverage reached 96.30% for the backend and 76.20% for the frontend. See [testing](TESTING.md), [architecture and limitations](ARCHITECTURE.md), [API](API_DOCUMENTATION.md), [containers and CI](DOCKER.md) and [deployment](DEPLOYMENT.md).
