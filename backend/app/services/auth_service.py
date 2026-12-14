from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.schemas.user import UserCreate

from app.repositories.user_repository import (
    get_user_by_email,
    create_user
)

from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token
)


DUMMY_HASH = hash_password(
    "dummy-password-for-timing-check"
)


def register_user(
    db: Session,
    data: UserCreate
):

    existing_user = get_user_by_email(
        db,
        data.email
    )

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    try:

        user = create_user(
            db=db,
            name=data.name,
            email=data.email,
            hashed_password=hash_password(
                data.password
            )
        )

        db.commit()
        db.refresh(user)

        return user

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to register user"
        ) from None


def authenticate_user(
    db: Session,
    email: str,
    password: str
):

    user = get_user_by_email(db, email)

    stored_hash = (
        user.password_hash
        if user
        else DUMMY_HASH
    )

    valid_password = verify_password(
        password,
        stored_hash
    )

    if not user or not valid_password:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    return {
        "access_token": create_access_token(
            user.id
        ),
        "token_type": "bearer"
    }