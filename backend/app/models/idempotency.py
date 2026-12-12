from sqlalchemy import (
    Column, Integer, String,
    ForeignKey, DateTime,
    UniqueConstraint, func
)

from app.database import Base


class IdempotencyKey(Base):

    __tablename__ = "idempotency_keys"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "request_key",
            name="unique_user_request"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    request_key = Column(
        String(100),
        nullable=False
    )

    request_hash = Column(
        String(64),
        nullable=False
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )