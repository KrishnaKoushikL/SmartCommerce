from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Product

router = APIRouter(prefix="/api/v1", tags=["Catalogue"])


@router.get("/categories")
def categories(db: Session = Depends(get_db)) -> list[str]:
    return list(db.scalars(select(Product.category).where(
        Product.is_active.is_(True)
    ).distinct().order_by(Product.category)))

