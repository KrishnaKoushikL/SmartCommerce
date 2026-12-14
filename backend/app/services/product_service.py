from math import ceil
from app import catalogue_cache

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.product import (
    ProductCreate,
    ProductUpdate
)

from app.repositories import (
    product_repository,
    inventory_repository
)


def create_product(
    db: Session,
    data: ProductCreate
):

    try:

        product = product_repository.create_product(
            db,
            data.model_dump()
        )

        if product.stock_quantity > 0:

            inventory_repository.create_inventory_log(
                db=db,
                product_id=product.id,
                quantity_change=product.stock_quantity,
                operation_type="INITIAL_STOCK"
            )

        db.commit()
        catalogue_cache.invalidate()
        db.refresh(product)

        return product

    except Exception:

        db.rollback()
        raise


def list_products(
    db: Session,
    page: int,
    page_size: int,
    search: str | None = None,
    category: str | None = None
):

    products, total = product_repository.get_products(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        category=category
    )

    return {
        "items": products,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size)
    }


def get_product(
    db: Session,
    product_id: int
):

    product = product_repository.get_product_by_id(
        db,
        product_id
    )

    if product is None:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


def update_product(
    db: Session,
    product_id: int,
    data: ProductUpdate
):

    try:

        product = product_repository.get_product_by_id(
            db=db,
            product_id=product_id,
            for_update=True
        )

        if product is None:

            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        update_data = data.model_dump(
            exclude_unset=True
        )

        for field in ("name", "category", "price"):

            if field in update_data and update_data[field] is None:

                raise HTTPException(
                    status_code=422,
                    detail=f"{field} cannot be null"
                )

        product = product_repository.update_product(
            db,
            product,
            update_data
        )

        db.commit()
        catalogue_cache.invalidate()
        db.refresh(product)

        return product

    except Exception:

        db.rollback()
        raise


def delete_product(
    db: Session,
    product_id: int
):

    try:

        product = product_repository.get_product_by_id(
            db=db,
            product_id=product_id,
            for_update=True
        )

        if product is None:

            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        product_repository.soft_delete_product(
            db,
            product
        )

        db.commit()
        catalogue_cache.invalidate()

        return {
            "message": "Product deleted successfully",
            "product_id": product_id
        }

    except Exception:

        db.rollback()
        raise