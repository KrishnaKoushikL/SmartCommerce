from sqlalchemy import (
    Column, Integer, Numeric, String,
    ForeignKey, CheckConstraint,
    UniqueConstraint
)

from app.database import Base


class OrderItem(Base):

    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_item_quantity"
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="check_item_price"
        ),
        UniqueConstraint(
            "order_id",
            "product_id",
            name="unique_order_product"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False,
        index=True
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False,
        index=True
    )

    product_name = Column(String(150), nullable=False)

    quantity = Column(
        Integer,
        nullable=False
    )

    unit_price = Column(
        Numeric(12, 2),
        nullable=False
    )