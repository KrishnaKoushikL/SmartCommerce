from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)


class ProductCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=150
    )

    description: str | None = Field(
        default=None,
        max_length=5000
    )

    category: str = Field(
        min_length=2,
        max_length=100
    )

    price: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    stock_quantity: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    image_url: str | None = Field(
        default=None,
        max_length=500
    )

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )


class ProductUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    description: str | None = Field(
        default=None,
        max_length=5000
    )

    category: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    image_url: str | None = Field(
        default=None,
        max_length=500
    )

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )


class ProductResponse(BaseModel):

    id: int
    name: str
    sku: str
    description: str | None
    category: str
    price: Decimal
    stock_quantity: int
    image_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class ProductListResponse(BaseModel):

    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int