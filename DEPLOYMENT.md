# SmartCommerce deployment runbook

[Source code and CI](https://github.com/KrishnaKoushikL/SmartCommerce) are public. The [Vercel storefront](https://smartcommerce-krishnakoushikl.vercel.app) calls the [Render API](https://smartcommerce-api-1fm2.onrender.com/api/v1/products). The demonstration uses the existing Neon Free project with its own database. Redis is disabled. Obtain separate approval for a push, cloud creation, database changes and deployment. Importing a repository or applying a Blueprint can start a build immediately. Do not connect a provider before approval.

## ₹0 gate

Check plan names, remaining shared allowances, billing controls and restrictions before each release. Use personal demonstration data only. Stop if a card, upgrade, billable overage, additional agreement or paid feature is required. No account balances were inspected. Free allocations can change.

| Provider | Published allowance and operating rule |
|---|---|
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard public repository runners are free. Check private repository credits and artifact storage first. Require blocked overages and use standard Ubuntu only. Only reviewed source and synthetic test data belong in this public repository. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Free personal, noncommercial use under the [terms](https://vercel.com/legal/terms). Use the included domain and standard build. Pause at limits. No commercial checkout. |
| [Render Free](https://render.com/docs/free) | 750 instance hours per workspace per month. A web service sleeps after 15 idle minutes and may take about a minute to wake. Use one service, no disk, no keepalive jobs and no payment method. Bandwidth or build limits can suspend service or builds. |
| [Neon Free](https://neon.com/pricing) | 100 CU-hours monthly, 1 GB storage and 5 GB egress per project. Check headroom including development and test usage. Allow compute to sleep. |
| [Upstash Free](https://upstash.com/pricing/redis) | Optional 500,000 commands monthly. Leave disabled initially. Cache requests may issue several commands. |

## Maintaining the deployed demo

Use the existing services. Do not recreate the database, administrator or sample data for routine releases. Review both CI jobs for the intended main commit and verify remaining free allowances. Render uses manual deployment. For a backend change, deploy the approved revision from the service dashboard. Check [liveness](https://smartcommerce-api-1fm2.onrender.com/api/v1/health) and [database readiness](https://smartcommerce-api-1fm2.onrender.com/api/v1/ready). For a frontend change, explicitly deploy the reviewed main revision in the connected Vercel project. Confirm the production alias after the build. Keep the production URL settings below unchanged unless a hostname moves. Never use production for the regression suite.

The dedicated runtime role has no application table access in the existing development and test databases at the time of the role review. Those databases retain default PUBLIC connection rights. Review grants after schema changes. A separate non-login owner holds the demo schema objects. For future migrations the authorized provisioning login must assume that owner role on the demo connection before executing DDL. The initial migration example below assumes a directly usable authorized owner connection. Never enable login on the owner or grant DDL to the application for convenience.

## Initial release order after authorization

1. Review the exact Git diff, staged files and secret scan. Select the approved release commit on main. Require both jobs in [CI](.github/workflows/ci.yml) to pass on that SHA. Check [Docker verification](DOCKER.md). Record the last good commit, frontend release, backend release and database revision.
2. Select an available stable lowercase Vercel production hostname. Reserve it without publishing if possible. If the final name changes, correct FRONTEND_ORIGIN on Render before testing. Preview aliases are deliberately excluded.
3. After database approval, create an **empty** smartcommerce_demo database in the intended Neon Free project. Never clone customer data. Keep neondb for development and smartcommerce_test for tests. Use a dedicated migration owner and a separate runtime login with only connect, schema usage, application table DML, sequence usage and read access to alembic_version. Verify neither login can access unrelated databases. If role isolation cannot be enforced, stop and request a separate approved Free project. Check the exact dashboard project and endpoint before supplying a URL. Never run the development catalogue seeder here.
4. Run the migration procedure below from the reviewed checkout. Grant runtime privileges on the new tables. Test readiness before opening traffic.
5. Apply [render.yaml](render.yaml) on the approved branch using Render Blueprint. Inspect the preview for exactly one free Docker web service, backend root, ./Dockerfile and context dot. Decline any extra resources. Supply the runtime URL and exact frontend origin. Render generates a separate secret. Keep automatic deploys off. The non-root image runs Uvicorn on 0.0.0.0 port 8000 with proxy and access logging options defined in [the Dockerfile](backend/Dockerfile). Check startup and both probes. Record the actual HTTPS service origin.
6. Import the approved revision into Vercel Hobby with project root frontend and Node 24. Use [vercel.json](frontend/vercel.json), Vite, npm ci, npm run build -- --mode vercel and dist. Set the public API value before building. Git deployment is disabled in configuration. Approve the initial production release explicitly and verify automatic deployments remain off. Confirm the final origin matches Render. Subsequent releases require an explicit build of the reviewed revision.
7. After explicit data approval use the interactive backend command `python -m scripts.create_admin` against the isolated demo only. Create synthetic products via the admin UI. Never publish admin credentials. Use synthetic shopper details for the smoke journey.

## Environment

See [backend template](backend/.env.production.example) and [frontend template](frontend/.env.production.example). Keep secrets in provider settings. Production backend ignores dotenv files.

| Variable | Meaning |
|---|---|
| APP_ENV, PORT | production and 8000 on Render |
| FRONTEND_ORIGIN | https://smartcommerce-krishnakoushikl.vercel.app without a trailing slash |
| SSL_CERT_FILE | Render uses /usr/local/lib/python3.14/site-packages/certifi/cacert.pem with verified TLS. Recheck the installed CA path when upgrading Python. |
| DATABASE_URL | postgresql+psycopg direct Neon endpoint, URL-encoded credentials, database smartcommerce_demo, query sslmode=verify-full&sslrootcert=system&channel_binding=require. Use a current libpq and system CA roots. |
| SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES | Independent randomly generated signing secret of at least 32 characters, HS256 and 30 minutes. Never reuse a test key. |
| POOL_SIZE, POOL_OVERFLOW, POOL_TIMEOUT | 2 persistent plus 1 extra per process, 5 seconds waiting for a slot. One worker. |
| AUTH_RPM, API_RPM | Defaults 30 and 240 per peer per process. Proxy clients can share quotas. Never trust arbitrary forwarded headers. |
| REDIS_URL | Omit. If separately approved use a dedicated rediss URI without query options, never an HTTP REST token. Public catalogue entries expire after 30 seconds. Failures fall back to SQL. Remove the variable and restart if unhealthy. |
| VITE_API_URL | Only public frontend setting. Use https://smartcommerce-api-1fm2.onrender.com/api/v1 without a trailing slash. Rebuild after changes. |

## Manual migrations on Free

Use a fresh PowerShell process from the project root with the backend venv installed. Schedule a write freeze, verify a recoverable demo-only backup for existing data and review migration scripts. Render [pre-deploy commands](https://render.com/docs/blueprint-spec) require paid compute. Run once from the operator machine. Never run migrations on every startup. Keep credentials out of shell history and transcripts.

```powershell
Set-Location backend
$env:APP_ENV = 'production'
$env:FRONTEND_ORIGIN = Read-Host 'Exact production frontend origin'
$env:SECRET_KEY = .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
$env:DATABASE_URL = (New-Object System.Net.NetworkCredential('', (Read-Host 'Demo owner URL' -AsSecureString))).Password
.\venv\Scripts\python.exe -m alembic heads
.\venv\Scripts\python.exe -m alembic current
```

The temporary key is for CLI validation only. Check the target and expected head 10c0a1010001 before continuing. The migration environment checks current_database() inside the transaction. Stop on any error.

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Migration failed' }
.\venv\Scripts\python.exe -m alembic check
if ($LASTEXITCODE) { throw 'Schema drift' }
.\venv\Scripts\python.exe -m alembic current
```

Close this shell immediately afterward. Use a new shell and the runtime URL for any authorized admin operation. Do not reuse owner credentials on Render.

## Acceptance and recovery

```powershell
$api = Read-Host 'Actual HTTPS API base ending in /api/v1'
$site = Read-Host 'Exact Vercel origin'
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/ready"
Invoke-RestMethod "$api/products"
curl.exe -i -X OPTIONS "$api/orders" -H "Origin: $site" -H "Access-Control-Request-Method: POST" -H "Access-Control-Request-Headers: authorization,content-type,idempotency-key"
curl.exe -I "$site/admin"
```

Expect healthy, ready, catalogue JSON, exact CORS origin and HTML with CSP, nosniff and frame denial. Verify a foreign origin receives no allow-origin header. Refresh /admin and a product URL in a browser. Check login, cart, a single authorized demo checkout, cancellation and stock restoration. Inspect redacted logs by request ID. GitHub CI checks the application and containers. See [live acceptance results](TESTING.md).

- Cold start or 503 — wait for wakeup, then inspect TLS, grants and head. Startup refuses an unavailable or stale demo schema. Health is process-only. Avoid polling readiness continuously.
- Failed browser requests — compare exact origin, compiled API base and CSP. Rebuild for URL changes. For 429 respect Retry-After. For uncertain checkout outcomes reuse the same idempotency key.
- Failed release — suspend writes and restore the previous compatible frontend and backend revisions manually. If the schema differs, the old image can refuse startup. Prefer a reviewed forward repair. Restore only into a separately approved isolated target after reconciling writes and verifying a backup. Never automatically downgrade, drop tables or overwrite a live database. Repeat smoke checks before resuming traffic.
