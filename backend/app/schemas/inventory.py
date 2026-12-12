from datetime import datetime

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)


class RestockRequest(BaseModel):

    product_id: int = Field(gt=0)

    quantity: int = Field(
        gt=0,
        le=2147483647
    )

    model_config = ConfigDict(
        extra="forbid"
    )


class InventoryLogResponse(BaseModel):

    id: int
    product_id: int
    quantity_change: int
    operation_type: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class RestockResponse(BaseModel):

    message: str
    product_id: int
    previous_stock: int
    added_quantity: int
    current_stock: int


class InventoryLogListResponse(BaseModel):

    items: list[InventoryLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int