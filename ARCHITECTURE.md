# SmartCommerce architecture

## Request paths

```mermaid
flowchart LR
  Browser -->|static SPA| Vercel
  Browser -->|HTTPS JSON and bearer token| Render
  Render --> Router[FastAPI routers]
  Router --> Service[Services]
  Service --> Repo[SQLAlchemy repositories]
  Repo -->|verified TLS| Neon[(Neon demo)]
  Service -. public pages only .-> Redis[(Optional Redis)]
```

The diagram describes the proposed demo. Vercel serves static assets with an index fallback. The browser calls Render directly, so CSP and API CORS both matter. Only the API receives database credentials. The local alternative keeps the API behind Nginx.

```mermaid
flowchart LR
  Local[Browser on loopback] --> Web[Nginx SPA]
  Web -->|/api/v1| API[Uvicorn]
  DB[(PostgreSQL)] -->|healthy| Migration[Alembic]
  Migration -->|success| API
  API --> DB
  API -. optional .-> Cache[(Redis)]
```

## Core schema

Selected columns and relationships. The database generates unique SC-prefixed SKUs. Order lines are unique per order and product. Request keys are unique per user.

```mermaid
erDiagram
  USERS ||--o{ ORDERS : places
  USERS ||--o{ IDEMPOTENCY_KEYS : owns
  ORDERS |o--o{ IDEMPOTENCY_KEYS : resolves
  ORDERS ||--o{ ORDER_ITEMS : contains
  PRODUCTS ||--o{ ORDER_ITEMS : references
  PRODUCTS ||--o{ INVENTORY_LOGS : changes
  USERS {
    int id PK
    string email
    string role
  }
  PRODUCTS {
    int id PK
    string sku UK
    decimal price
    int stock_quantity
    boolean is_active
  }
  ORDERS {
    int id PK
    int user_id FK
    decimal total_amount
    string status
  }
  ORDER_ITEMS {
    int order_id FK
    int product_id FK
    string product_name
    decimal unit_price
    int quantity
  }
  IDEMPOTENCY_KEYS {
    int user_id FK
    string request_key
    string request_hash
    int order_id FK
  }
  INVENTORY_LOGS {
    int id PK
    int product_id FK
  }
```

## Checkout

```mermaid
sequenceDiagram
  actor Shopper
  participant UI as React
  participant API as FastAPI
  participant DB as PostgreSQL
  Shopper->>UI: Review cart
  UI->>API: POST /cart/validate
  API-->>UI: Current price and availability
  UI->>API: POST /orders with bearer token and idempotency key
  API->>DB: Reserve user key and normalized request hash
  alt Prior request
    API->>DB: Read existing reservation
    API-->>UI: Original order or conflict for changed input
  else New request
    API->>DB: Lock requested product rows and recheck
    alt Invalid stock or changed price
      API->>DB: Roll back
      API-->>UI: Conflict
    else Available
      API->>DB: Save order, snapshots, stock, logs and key together
      API->>DB: Commit
      API->>API: Invalidate public catalogue cache
      API-->>UI: Created order
    end
  end
  Note over UI,API: Retry a lost response with the same key
```

Cart previews reserve nothing. The transaction is authoritative. Cancellation restores stock with an audit trail. Order reads batch related rows to avoid a query per line. Historical names backfilled before snapshots existed reflect names at migration time.

## Security and operational limits

Argon2 hashes protect passwords. JWTs carry authentication and backend dependencies enforce roles and ownership. The frontend keeps cart data in browser storage. Validation errors omit raw payloads. Structured request logs include request IDs, route templates, status and elapsed time. Production disables interactive docs and checks the selected database and migration head on startup.

The cache stores only public catalogue pages. A generation change invalidates old entries. A failed invalidation can leave a stale display for up to 30 seconds. SQL still controls checkout. Per-process rate limits can group users behind a proxy and reset on restart. A sleeping free instance can delay the first request. The demo has no payment processor, uptime commitment or sustained-load validation.

## Change verification

A pull request, supported branch push or manual workflow dispatch runs two Ubuntu jobs. The application job audits dependencies, lints, builds both frontend modes, checks a simulated Vercel route, migrates isolated PostgreSQL, enforces 90% backend coverage and runs three browser engines. The container job checks Compose health, migration completion, proxy routes and cache failure recovery. Both jobs must pass for the intended revision before a manual release. Neither publishes images nor deploys.
