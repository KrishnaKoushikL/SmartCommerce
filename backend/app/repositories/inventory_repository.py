from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.inventory import InventoryLog


def create_inventory_log(
    db: Session,
    product_id: int,
    quantity_change: int,
    operation_type: str
):

    log = InventoryLog(
        product_id=product_id,
        quantity_change=quantity_change,
        operation_type=operation_type
    )

    db.add(log)
    db.flush()

    return log


def get_inventory_logs(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    product_id: int | None = None
):

    filters = []

    if product_id is not None:

        filters.append(
            InventoryLog.product_id == product_id
        )

    count_statement = (
        select(func.count(InventoryLog.id))
        .where(*filters)
    )

    total = db.scalar(count_statement) or 0

    statement = (
        select(InventoryLog)
        .where(*filters)
        .order_by(InventoryLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    logs = db.scalars(statement).all()

    return logs, total