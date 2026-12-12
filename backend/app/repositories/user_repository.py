from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_user_by_email(
    db: Session,
    email: str
):

    statement = select(User).where(
        User.email == email.lower()
    )

    return db.scalar(statement)


def get_user_by_id(
    db: Session,
    user_id: int
):

    return db.get(User, user_id)


def create_user(
    db: Session,
    name: str,
    email: str,
    hashed_password: str
):

    user = User(
        name=name,
        email=email.lower(),
        password_hash=hashed_password,
        role="customer"
    )

    db.add(user)
    db.flush()

    return user