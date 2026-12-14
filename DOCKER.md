# SmartCommerce local containers and CI

**Runtime pending.** Windows has no Linux engine. No local image or hosted job has run successfully yet. After push approval, require a green Ubuntu containers job for the reviewed commit. It builds api, migrate and web, waits for PostgreSQL, Redis, FastAPI and Nginx health, checks the migration exit code and Alembic drift, exercises HTML, SPA, liveness, readiness, products and access control through Nginx, confirms Redis population, then repeats smoke checks with Redis stopped. Its exit trap removes only runner project volumes. Record the run URL and commit before marking Linux runtime verified. Local Windows execution remains separate.

## Start on Windows

Use a Docker Engine that runs Linux containers with Docker Compose v2 or newer supporting `--wait`. The local stack has no cloud dependencies. The commands below are for PowerShell in D:\SmartCommerce. The Python interpreter is only used on the host to generate secrets and run the smoke check.

~~~powershell
.\backend\venv\Scripts\python.exe scripts\init_compose.py
docker compose --env-file .env.compose config --quiet
docker compose --env-file .env.compose up -d --build --wait --wait-timeout 180
docker compose --env-file .env.compose ps -a
.\backend\venv\Scripts\python.exe scripts\check_stack.py
~~~

The initializer is a one-time step. It creates a new ignored .env.compose with independent random hexadecimal values and refuses to overwrite it. It does not read either backend environment file. See [.env.compose.example](.env.compose.example) for variable names. The backend and frontend examples cover non-container development. Never paste rendered Compose configuration into logs or tickets because interpolation includes secrets.

Visit [the storefront](http://127.0.0.1:8080/) or [admin sign-in](http://127.0.0.1:8080/admin/login). Nginx serves the compiled React app and forwards /api/ to FastAPI privately. Direct navigation to a client route should return the app shell. Nginx is the only published service. The default binding is IPv4 loopback. If you change SC_WEB_PORT in the file, set the same process variable for the smoke script.

The new local PostgreSQL volume starts empty. No Neon records are copied. To create a local admin deliberately, run the interactive command below, then create local products through the dashboard. It does not seed any products.

~~~powershell
docker compose --env-file .env.compose exec api python -m scripts.create_admin
~~~

## Optional Redis

~~~powershell
docker compose --env-file .env.compose -f compose.yaml -f compose.redis.yaml up -d --build --wait --wait-timeout 180
.\backend\venv\Scripts\python.exe scripts\check_stack.py
~~~

Redis is a private, disposable cache with a 64 MB key eviction threshold. It does not persist application data. Only the API gets REDIS_URL. The database and migration job work without Redis. To return to the default configuration, stop the override stack using the command below, then start the base stack.

~~~powershell
docker compose --env-file .env.compose -f compose.yaml -f compose.redis.yaml down
~~~

For a base-only stack, use `docker compose --env-file .env.compose down`. These commands leave the named PostgreSQL volume in place. Retain the same password and database name when restarting with that volume. Do not use volume removal to troubleshoot a credential mismatch.

## Startup and isolation

1. PostgreSQL initializes smartcommerce_local on its own named volume. Database access stays on the Compose network.
2. The one-shot migrate service waits for PostgreSQL, then runs Alembic upgrade head. Exit code zero is expected. A failure prevents API startup. Inspect `docker compose --env-file .env.compose logs migrate` if needed.
3. The non-root API starts when migration succeeds. The API liveness check is separate from the smoke check, which also reads the catalogue and checks the administrator guard.
4. The non-root web container waits for the API and checks the proxied health route. The build uses a fixed same-origin API URL. No frontend secret is needed.

Build contexts allow only the required files. Migration scripts and the interactive admin command ship with the API. The Windows virtual environment, test fixtures, environment files and browser reports are excluded. Proxy headers are disabled in Uvicorn. The local proxy therefore shares a rate-limit bucket across clients. This local configuration is intended for a single developer. Redis and PostgreSQL do not publish host ports.

## GitHub Actions

[ci.yml](.github/workflows/ci.yml) defines two Linux jobs. It listens for pull requests, pushes to main or feature/complete-smartcommerce, and manual runs. Repository permissions are read-only. Actions are pinned to release commit hashes. No publishing or hosting credentials are used.

- The application job creates its own virtual environment, runs Ruff and dependency audits, then runs frontend lint, coverage and build checks. It creates a fresh PostgreSQL 17 container bound to runner loopback. A new runner-only backend/.env.test supplies a random password and signing key. The job runs migrations, checks schema drift, enforces 90% backend coverage and runs the three browser workflows. It retains test reports for seven days.
- The container job creates a run-specific Compose project and uses smartcommerce_test. It checks both configurations, builds the Redis-enabled stack, verifies routing, authentication and cache population, stops Redis and repeats the smoke test. Its exit trap removes only that ephemeral CI project and its volume.

The workflow runs only once available on GitHub. No remote run is implied by local lint results. Review the repository's included Actions allowance before enabling hosted execution.

## Verification boundaries

The standalone Docker Compose validator can check both configurations without an engine. Hadolint checks Dockerfile syntax and common build issues. Actionlint checks workflow syntax and expressions. These checks cannot prove that an image builds, a container starts, or a hosted job passes. Runtime evidence requires a Linux container engine. See [TESTING.md](TESTING.md) for native test commands.
