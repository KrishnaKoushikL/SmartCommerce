# Migration verification | 12 December 2026

Alembic reported no drift in smartcommerce_test at 10c0a1010001. Development revision was checked through read-only access. Upgrade and downgrade exercises ran exclusively in a new local PostgreSQL 17 cluster. The script binds loopback on a temporary port and requires the expected database name, server address and generated data directory. A first attempt refused a CIDR-formatted IP. Using PostgreSQL host() resolved the representation difference without relaxing the directory check.

1. Initialized a fresh cluster, created an empty smartcommerce_test database and upgraded to 3e4284335145.
2. Created two same-name products including one inactive product and an order referencing it. Upgraded to 10c0a1010001. Verified distinct generated SKUs, a database uniqueness constraint and the product name snapshot.
3. Renamed and repriced the product. The original name and unit price remained on the order. Five invalid writes failed with the expected PostgreSQL check constraint, foreign key or NOT NULL codes. Savepoints isolated failures.
4. Downgraded to the first revision and checked that the SKU disappeared while the original order price remained. Re-upgraded and confirmed the product name was reconstructed from the current product.
5. Downgraded to base, checked that no domain tables remained, rebuilt head and ran Alembic's metadata consistency check.
6. Ran all three browser workflows. All six business tables were empty afterward. The script stopped and removed the generated local cluster.

**Rollback limitation:** the downgrade drops the name snapshot column. A later upgrade cannot recover historical names that differ from the current catalogue. A backup would be needed to preserve those snapshots through a persistent downgrade. Neither Neon database was downgraded.
