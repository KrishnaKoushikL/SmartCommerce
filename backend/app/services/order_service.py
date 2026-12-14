import hashlib
import json

from decimal import Decimal
from math import ceil
from app import catalogue_cache

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.order import OrderCreate

from app.repositories import (
    order_repository,
    inventory_repository,
    idempotency_repository
)


MAX_STOCK = 2147483647
MAX_ORDER_AMOUNT = Decimal("9999999999.99")


ALLOWED_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set()
}


def generate_request_hash(data: OrderCreate):

    items = sorted(
        [
            item.model_dump(mode="json", exclude_none=True)
            for item in data.items
        ],
        key=lambda item: item["product_id"]
    )

    payload = json.dumps(
        {"items": items},
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def build_order_response(
    db: Session,
    order,
    items=None
):
    if items is None:
        items = order_repository.get_order_items(db, order.id)

    return {
        "id": order.id,
        "user_id": order.user_id,
        "total_amount": order.total_amount,
        "status": order.status,
        "created_at": order.created_at,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": (
                    item.unit_price * item.quantity
                )
            }
            for item in items
        ]
    }


def create_order(
    db: Session,
    user_id: int,
    data: OrderCreate,
    request_key: str
):

    try:

        request_hash = generate_request_hash(data)

        record_id = (
            idempotency_repository.reserve_idempotency_key(
                db=db,
                user_id=user_id,
                request_key=request_key,
                request_hash=request_hash
            )
        )

        # Handle duplicate requests

        if record_id is None:

            existing = (
                idempotency_repository.get_idempotency_key(
                    db=db,
                    user_id=user_id,
                    request_key=request_key
                )
            )

            if existing is None:

                raise HTTPException(
                    status_code=409,
                    detail="Unable to resolve request key"
                )

            if existing.request_hash != request_hash:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Idempotency key already used "
                        "with a different request"
                    )
                )

            if existing.order_id is None:

                raise HTTPException(
                    status_code=409,
                    detail="Order request is incomplete"
                )

            order = order_repository.get_order_by_id(
                db=db,
                order_id=existing.order_id,
                user_id=user_id
            )

            if order is None:

                raise HTTPException(
                    status_code=404,
                    detail="Existing order not found"
                )

            response = build_order_response(
                db,
                order
            )

            db.rollback()

            return response

        # Lock all requested products

        product_ids = [
            item.product_id
            for item in data.items
        ]

        products = order_repository.lock_products(
            db=db,
            product_ids=product_ids
        )

        total_amount = Decimal("0.00")

        # Validate every product before modifying stock

        for item in data.items:

            product = products.get(item.product_id)

            if product is None:

                raise HTTPException(
                    status_code=404,
                    detail=(
                        f"Product {item.product_id} "
                        "not found or inactive"
                    )
                )

            if item.expected_price is not None and item.expected_price != product.price:
                raise HTTPException(status_code=409, detail=f"Price changed for {product.name}. Review cart.")

            if product.stock_quantity < item.quantity:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Insufficient stock for "
                        f"{product.name}. "
                        f"Available: "
                        f"{product.stock_quantity}"
                    )
                )

            total_amount += (
                product.price * item.quantity
            )

        if total_amount > MAX_ORDER_AMOUNT:

            raise HTTPException(
                status_code=400,
                detail="Order amount exceeds maximum limit"
            )

        # Create order

        order = order_repository.create_order(
            db=db,
            user_id=user_id,
            total_amount=total_amount
        )

        # Create items and deduct inventory

        for item in data.items:

            product = products[item.product_id]

            order_repository.create_order_item(
                db=db,
                order_id=order.id,
                product_id=product.id,
                quantity=item.quantity,
                product_name=product.name,
                unit_price=product.price
            )

            product.stock_quantity -= item.quantity

            inventory_repository.create_inventory_log(
                db=db,
                product_id=product.id,
                quantity_change=-item.quantity,
                operation_type="ORDER"
            )

        # Associate request key with the order

        idempotency_repository.complete_idempotency_key(
            db=db,
            record_id=record_id,
            order_id=order.id
        )

        response = build_order_response(
            db,
            order
        )

        # Commit all operations together

        db.commit()
        catalogue_cache.invalidate()

        return response

    except Exception:

        db.rollback()
        raise


def get_order(
    db: Session,
    order_id: int,
    user_id: int | None = None
):

    order = order_repository.get_order_by_id(
        db=db,
        order_id=order_id,
        user_id=user_id
    )

    if order is None:

        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return build_order_response(
        db,
        order
    )


def list_orders(
    db: Session,
    page: int,
    page_size: int,
    user_id: int | None = None,
    status: str | None = None,
    search: str | None = None
):

    orders, total = order_repository.get_orders(
        db=db,
        page=page,
        page_size=page_size,
        user_id=user_id,
        status=status,
        search=search
    )
    groups = order_repository.items_by_order(db, orders)

    return {
        "items": [
            build_order_response(db, order, groups[order.id])
            for order in orders
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size)
    }


def cancel_order(
    db: Session,
    order_id: int,
    user_id: int | None = None
):

    try:

        order = order_repository.get_order_by_id(
            db=db,
            order_id=order_id,
            user_id=user_id,
            for_update=True
        )

        if order is None:

            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        # Repeated cancellation must not restore stock twice

        if order.status == "cancelled":

            db.rollback()

            return {
                "message": "Order already cancelled",
                "order_id": order_id,
                "status": "cancelled"
            }

        if order.status not in {
            "pending",
            "confirmed"
        }:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Order cannot be cancelled "
                    "after shipment"
                )
            )

        items = order_repository.get_order_items(
            db,
            order.id
        )

        product_ids = [
            item.product_id
            for item in items
        ]

        products = order_repository.lock_products(
            db=db,
            product_ids=product_ids,
            active_only=False
        )

        # Restore inventory

        for item in items:

            product = products.get(item.product_id)

            if product is None:

                raise HTTPException(
                    status_code=409,
                    detail="Unable to restore inventory"
                )

            new_stock = (
                product.stock_quantity + item.quantity
            )

            if new_stock > MAX_STOCK:

                raise HTTPException(
                    status_code=409,
                    detail="Stock exceeds maximum limit"
                )

            product.stock_quantity = new_stock

            inventory_repository.create_inventory_log(
                db=db,
                product_id=product.id,
                quantity_change=item.quantity,
                operation_type="CANCELLATION"
            )

        order_repository.update_order_status(
            db=db,
            order=order,
            new_status="cancelled"
        )

        db.commit()
        catalogue_cache.invalidate()

        return {
            "message": "Order cancelled successfully",
            "order_id": order_id,
            "status": "cancelled"
        }

    except Exception:

        db.rollback()
        raise


def update_order_status(
    db: Session,
    order_id: int,
    new_status: str
):

    if new_status == "cancelled":

        return cancel_order(
            db=db,
            order_id=order_id
        )

    try:

        order = order_repository.get_order_by_id(
            db=db,
            order_id=order_id,
            for_update=True
        )

        if order is None:

            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.status == new_status:

            response = build_order_response(
                db,
                order
            )

            db.rollback()

            return response

        allowed = ALLOWED_TRANSITIONS.get(
            order.status,
            set()
        )

        if new_status not in allowed:

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot change order status "
                    f"from {order.status} "
                    f"to {new_status}"
                )
            )

        order_repository.update_order_status(
            db=db,
            order=order,
            new_status=new_status
        )

        response = build_order_response(
            db,
            order
        )

        db.commit()
        catalogue_cache.invalidate()

        return response

    except Exception:

        db.rollback()
        raise