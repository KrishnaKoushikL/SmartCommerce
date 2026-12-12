from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product


def lock_products(
    db: Session,
    product_ids: list[int],
    active_only: bool = True
):

    statement = select(Product).where(
        Product.id.in_(product_ids)
    )

    if active_only:

        statement = statement.where(
            Product.is_active.is_(True)
        )

    statement = (
        statement
        .order_by(Product.id.asc())
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    products = db.scalars(statement).all()

    return {
        product.id: product
        for product in products
    }


def create_order(
    db: Session,
    user_id: int,
    total_amount
):

    order = Order(
        user_id=user_id,
        total_amount=total_amount,
        status="pending"
    )

    db.add(order)
    db.flush()

    return order


def create_order_item(
    db: Session,
    order_id: int,
    product_id: int,
    quantity: int,
    unit_price
):

    order_item = OrderItem(
        order_id=order_id,
        product_id=product_id,
        quantity=quantity,
        unit_price=unit_price
    )

    db.add(order_item)
    db.flush()

    return order_item


def get_order_by_id(
    db: Session,
    order_id: int,
    user_id: int | None = None,
    for_update: bool = False
):

    statement = select(Order).where(
        Order.id == order_id
    )

    if user_id is not None:

        statement = statement.where(
            Order.user_id == user_id
        )

    if for_update:

        statement = (
            statement
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    return db.scalar(statement)


def get_order_items(
    db: Session,
    order_id: int
):

    statement = (
        select(OrderItem)
        .where(OrderItem.order_id == order_id)
        .order_by(OrderItem.id.asc())
    )

    return db.scalars(statement).all()


def get_orders(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    user_id: int | None = None,
    status: str | None = None
):

    filters = []

    if user_id is not None:

        filters.append(
            Order.user_id == user_id
        )

    if status is not None:

        filters.append(
            Order.status == status
        )

    count_statement = (
        select(func.count(Order.id))
        .where(*filters)
    )

    total = db.scalar(count_statement) or 0

    statement = (
        select(Order)
        .where(*filters)
        .order_by(Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    orders = db.scalars(statement).all()

    return orders, total


def update_order_status(
    db: Session,
    order: Order,
    new_status: str
):

    order.status = new_status

    db.flush()

    return order