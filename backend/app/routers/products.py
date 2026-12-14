from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin

from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse
)

from app.services import product_service
from app import catalogue_cache


router = APIRouter(
    prefix="/api/v1/products",
    tags=["Products"]
)


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED
)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return product_service.create_product(
        db,
        data
    )


@router.get(
    "",
    response_model=ProductListResponse
)
def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=150),
    category: str | None = Query(None, max_length=100),
    db: Session = Depends(get_db)
):

    return catalogue_cache.page(
        (page, page_size, search, category),
        lambda: product_service.list_products(db, page, page_size, search, category)
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db)
):

    return product_service.get_product(
        db,
        product_id
    )


@router.patch(
    "/{product_id}",
    response_model=ProductResponse
)
def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return product_service.update_product(
        db,
        product_id,
        data
    )


@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return product_service.delete_product(
        db,
        product_id
    )