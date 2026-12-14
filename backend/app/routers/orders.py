from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.database import get_db

from app.dependencies import (
    get_current_user,
    require_admin
)

from app.schemas.order import (
    OrderCreate,
    OrderResponse,
    OrderListResponse,
    OrderStatusUpdate,
    OrderCancelResponse
)

from app.services import order_service


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Orders"]
)


OrderStatus = Literal[
    "pending",
    "confirmed",
    "shipped",
    "delivered",
    "cancelled"
]


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED
)
def create_order(
    data: OrderCreate,
    request_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=100
    ),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    if current_user.role != "customer":

        raise HTTPException(
            status_code=403,
            detail="Only customers can place orders"
        )

    request_key = request_key.strip()

    if not request_key:

        raise HTTPException(
            status_code=422,
            detail="Idempotency key cannot be empty"
        )

    return order_service.create_order(
        db=db,
        user_id=current_user.id,
        data=data,
        request_key=request_key
    )


@router.get(
    "",
    response_model=OrderListResponse
)
def list_my_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=150),
    order_status: OrderStatus | None = Query(
        None,
        alias="status"
    ),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    return order_service.list_orders(
        db=db,
        page=page,
        page_size=page_size,
        user_id=current_user.id,
        search=search,
        status=order_status
    )


@router.get(
    "/admin/all",
    response_model=OrderListResponse
)
def list_all_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=150),
    order_status: OrderStatus | None = Query(
        None,
        alias="status"
    ),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return order_service.list_orders(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        status=order_status
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    user_id = (
        None
        if current_user.role == "admin"
        else current_user.id
    )

    return order_service.get_order(
        db=db,
        order_id=order_id,
        user_id=user_id
    )


@router.post(
    "/{order_id}/cancel",
    response_model=OrderCancelResponse
)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    user_id = (
        None
        if current_user.role == "admin"
        else current_user.id
    )

    return order_service.cancel_order(
        db=db,
        order_id=order_id,
        user_id=user_id
    )


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse | OrderCancelResponse
)
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):

    return order_service.update_order_status(
        db=db,
        order_id=order_id,
        new_status=data.status
    )