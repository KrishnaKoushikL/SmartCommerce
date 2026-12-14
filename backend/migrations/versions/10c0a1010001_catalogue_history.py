"""Stable SKUs, line item snapshots and list indexes."""
from alembic import op
import sqlalchemy as sa

revision = "10c0a1010001"
down_revision = "3e4284335145"
branch_labels = depends_on = None


def upgrade():
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column("products", sa.Column("sku", sa.String(24),
                  sa.Computed("'SC-' || id::text", persisted=True), nullable=False))
    op.create_unique_constraint("uq_products_sku", "products", ["sku"])
    op.add_column("order_items", sa.Column("product_name", sa.String(150)))
    op.execute("""
        UPDATE order_items AS item SET product_name = product.name
        FROM products AS product WHERE product.id = item.product_id
    """)
    op.alter_column("order_items", "product_name", nullable=False)
    op.create_index("ix_orders_user_page", "orders", ["user_id", "id"])
    op.create_index("ix_orders_status_page", "orders", ["status", "id"])
    op.create_index("ix_products_active_category_page", "products",
                    [sa.text("lower(category)"), "id"],
                    postgresql_where=sa.text("is_active IS TRUE"))


def downgrade():
    op.drop_index("ix_products_active_category_page", table_name="products")
    op.drop_index("ix_orders_status_page", table_name="orders")
    op.drop_index("ix_orders_user_page", table_name="orders")
    op.drop_column("order_items", "product_name")
    op.drop_constraint("uq_products_sku", "products", type_="unique")
    op.drop_column("products", "sku")
