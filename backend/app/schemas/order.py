from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)


class OrderItemCreate(BaseModel):

    product_id: int = Field(gt=0, le=2147483647)
    expected_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)

    quantity: int = Field(
        gt=0,
        le=10000
    )

    model_config = ConfigDict(
        extra="forbid"
    )


class OrderCreate(BaseModel):

    items: list[OrderItemCreate] = Field(
        min_length=1,
        max_length=100
    )

    model_config = ConfigDict(
        extra="forbid"
    )

    @model_validator(mode="after")
    def validate_unique_products(self):

        product_ids = [
            item.product_id
            for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):

            raise ValueError(
                "Duplicate products are not allowed"
            )

        return self


class OrderItemResponse(BaseModel):

    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(
        from_attributes=True
    )


class OrderResponse(BaseModel):

    id: int
    user_id: int
    total_amount: Decimal
    status: str
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(
        from_attributes=True
    )


class OrderListResponse(BaseModel):

    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class OrderStatusUpdate(BaseModel):

    status: Literal[
        "confirmed",
        "shipped",
        "delivered",
        "cancelled"
    ]

    model_config = ConfigDict(
        extra="forbid"
    )


class OrderCancelResponse(BaseModel):

    message: str
    order_id: int
    status: str