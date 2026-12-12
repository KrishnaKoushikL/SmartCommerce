from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin

from app.schemas.inventory import (
    RestockRequest,
    RestockResponse,
    InventoryLogListResponse
)

from app.services import inventory_service


router = APIRouter(
    prefix="/api/v1/inventory",
    tags=["Inventory"]
)


@router.post(
    "/restock",
    response_model=RestockResponse
)
def restock(
    data: RestockRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return inventory_service.restock_product(
        db,
        data
    )


@router.get(
    "/logs",
    response_model=InventoryLogListResponse
)
def inventory_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    product_id: int | None = Query(None, gt=0),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return inventory_service.list_inventory_logs(
        db=db,
        page=page,
        page_size=page_size,
        product_id=product_id
    )