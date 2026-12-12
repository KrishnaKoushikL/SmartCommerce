from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session

from app.models.product import Product


def create_product(db: Session, data: dict):

    product = Product(**data)

    db.add(product)
    db.flush()

    return product


def get_product_by_id(
    db: Session,
    product_id: int,
    active_only: bool = True,
    for_update: bool = False
):

    statement = select(Product).where(
        Product.id == product_id
    )

    if active_only:

        statement = statement.where(
            Product.is_active.is_(True)
        )

    if for_update:

        statement = statement.with_for_update()

    return db.scalar(statement)


def get_products(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    category: str | None = None
):

    filters = [
        Product.is_active.is_(True)
    ]

    if search:

        search_term = f"%{search}%"

        filters.append(
            or_(
                Product.name.ilike(search_term),
                Product.description.ilike(search_term)
            )
        )

    if category:

        filters.append(
            func.lower(Product.category)
            == category.lower()
        )

    count_statement = (
        select(func.count(Product.id))
        .where(*filters)
    )

    total = db.scalar(count_statement) or 0

    statement = (
        select(Product)
        .where(*filters)
        .order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    products = db.scalars(statement).all()

    return products, total


def update_product(
    db: Session,
    product: Product,
    data: dict
):

    for field, value in data.items():

        setattr(product, field, value)

    db.flush()

    return product


def soft_delete_product(
    db: Session,
    product: Product
):

    product.is_active = False

    db.flush()

    return product