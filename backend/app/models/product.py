from sqlalchemy import (
    Column, Integer, String, Text,
    Numeric, Boolean, DateTime,
    CheckConstraint, func
)

from app.database import Base


class Product(Base):

    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint(
            "price >= 0",
            name="check_product_price"
        ),
        CheckConstraint(
            "stock_quantity >= 0",
            name="check_product_stock"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    name = Column(
        String(150),
        nullable=False,
        index=True
    )

    description = Column(Text)

    category = Column(
        String(100),
        nullable=False,
        index=True
    )

    price = Column(
        Numeric(12, 2),
        nullable=False
    )

    stock_quantity = Column(
        Integer,
        default=0,
        nullable=False
    )

    image_url = Column(String(500))

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )