from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Product
from app.schemas.order import OrderCreate

router = APIRouter(prefix="/api/v1", tags=["Catalogue"])


@router.get("/categories")
def categories(db: Session = Depends(get_db)) -> list[str]:
    return list(db.scalars(select(Product.category).where(
        Product.is_active.is_(True)
    ).distinct().order_by(Product.category)))



@router.post("/cart/validate")
def validate_cart(cart: OrderCreate, db: Session = Depends(get_db)):
    """Non-reserving preview. Checkout repeats checks under row locks."""
    ids = [item.product_id for item in cart.items]
    products = {p.id: p for p in db.scalars(select(Product).where(
        Product.id.in_(ids), Product.is_active.is_(True)))}
    lines = []
    for item in cart.items:
        p = products.get(item.product_id)
        issue = None
        if not p:
            issue = "Unavailable"
        elif p.stock_quantity < item.quantity:
            issue = "Insufficient stock"
        elif item.expected_price is not None and item.expected_price != p.price:
            issue = "Price changed"
        lines.append({"id": item.product_id, "issue": issue,
                      "stock_quantity": p.stock_quantity if p else 0,
                      "price": str(p.price) if p else None})
    return {"valid": all(not line["issue"] for line in lines), "items": lines}
