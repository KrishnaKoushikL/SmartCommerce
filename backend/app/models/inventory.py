from sqlalchemy import (
    Column, Integer, String,
    ForeignKey, DateTime,
    CheckConstraint, func
)

from app.database import Base


class InventoryLog(Base):

    __tablename__ = "inventory_logs"

    __table_args__ = (
        CheckConstraint(
            "quantity_change != 0",
            name="check_inventory_change"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False,
        index=True
    )

    quantity_change = Column(
        Integer,
        nullable=False
    )

    operation_type = Column(
        String(30),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )