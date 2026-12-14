from sqlalchemy import (
    Column, Integer, String, Index,
    Numeric, ForeignKey, DateTime,
    CheckConstraint, func
)

from app.database import Base


class Order(Base):

    __tablename__ = "orders"

    __table_args__ = (
        Index("ix_orders_user_page", "user_id", "id"),
        Index("ix_orders_status_page", "status", "id"),
        CheckConstraint(
            "total_amount >= 0",
            name="check_order_total"
        ),
        CheckConstraint(
            "status IN ('pending', 'confirmed', "
            "'shipped', 'delivered', 'cancelled')",
            name="check_order_status"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    total_amount = Column(
        Numeric(12, 2),
        nullable=False
    )

    status = Column(
        String(20),
        default="pending",
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )