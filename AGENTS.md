# SmartCommerce contributor guide

- Inspect git status including untracked files before changes. Preserve local work. Never print credentials or commit dotenv files, logs, generated reports or build outputs.
- Keep HTTP input validation in schemas and routers, business transactions in services and database access in repositories. Keep checkout validation under product locks and invalidate public cache entries after commit.
- Use smartcommerce_test exclusively for automation and benchmarks. Keep neondb for development and smartcommerce_demo for the public demo. Never downgrade a shared database. See TESTING.md for the approved disposable rehearsal procedure.
- Run Ruff from backend, npm run lint and npm run test:coverage from frontend. Use the browser harness after UI, routing or authentication changes. It owns dist/test and both loopback ports. Preserve the backend 90% gate.
- Record measured results and pending checks in PROJECT_PROGRESS.md. Distinguish local simulation from hosted verification.
- Keep work local unless the owner approves a push, provisioning, migration or deployment. Preserve the ₹0 budget and existing credentials. See DEPLOYMENT.md for release checks.
