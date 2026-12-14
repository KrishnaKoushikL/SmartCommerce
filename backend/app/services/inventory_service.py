from math import ceil
from app import catalogue_cache

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.inventory import RestockRequest

from app.repositories import (
    product_repository,
    inventory_repository
)


MAX_STOCK = 2147483647


def restock_product(
    db: Session,
    data: RestockRequest
):

    try:

        product = product_repository.get_product_by_id(
            db=db,
            product_id=data.product_id,
            for_update=True
        )

        if product is None:

            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        previous_stock = product.stock_quantity

        new_stock = previous_stock + data.quantity

        if new_stock > MAX_STOCK:

            raise HTTPException(
                status_code=400,
                detail="Stock quantity exceeds maximum limit"
            )

        product.stock_quantity = new_stock

        inventory_repository.create_inventory_log(
            db=db,
            product_id=product.id,
            quantity_change=data.quantity,
            operation_type="RESTOCK"
        )

        db.commit()
        catalogue_cache.invalidate()

        return {
            "message": "Product restocked successfully",
            "product_id": data.product_id,
            "previous_stock": previous_stock,
            "added_quantity": data.quantity,
            "current_stock": new_stock
        }

    except Exception:

        db.rollback()
        raise


def list_inventory_logs(
    db: Session,
    page: int,
    page_size: int,
    product_id: int | None = None
):

    logs, total = inventory_repository.get_inventory_logs(
        db=db,
        page=page,
        page_size=page_size,
        product_id=product_id
    )

    return {
        "items": logs,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size)
    }