from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import Order, Product, User

router = APIRouter(prefix="/api/v1/admin", tags=["Analytics"],
                   dependencies=[Depends(require_admin)])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    active = Product.is_active.is_(True)
    stock = Product.stock_quantity
    products, units, empty, low = db.execute(select(
        func.count(Product.id), func.coalesce(func.sum(stock), 0),
        func.count().filter(stock == 0),
        func.count().filter(stock.between(1, 5))
    ).where(active)).one()
    alerts = db.execute(select(Product.id, Product.name, stock)
                        .where(active, stock <= 5).order_by(stock, Product.id).limit(10))
    statuses = db.execute(select(Order.status, func.count(Order.id))
                          .group_by(Order.status).order_by(Order.status)).all()
    delivered = Order.status == "delivered"
    revenue = db.scalar(select(func.coalesce(func.sum(Order.total_amount), 0))
                        .where(delivered))
    today = datetime.now(timezone.utc).date()
    first = today - timedelta(days=6)
    day = cast(func.timezone("UTC", Order.created_at), Date)
    daily = dict(db.execute(select(day, func.sum(Order.total_amount))
                            .where(delivered, day.between(first, today))
                            .group_by(day)).all())
    return {
        "products": products, "units": units,
        "customers": db.scalar(select(func.count(User.id)).where(User.role == "customer")),
        "orders": sum(n for _, n in statuses), "revenue": str(revenue),
        "statuses": [{"name": s, "value": n} for s, n in statuses],
        "inventory": [{"name": "Out", "value": empty}, {"name": "Low", "value": low},
                      {"name": "Healthy", "value": products - low - empty}],
        "alerts": [dict(row._mapping) for row in alerts],
        "sales": [{"name": date.strftime("%d %b"), "value": str(daily.get(date, 0))}
                  for date in (first + timedelta(days=i) for i in range(7))],
    }

