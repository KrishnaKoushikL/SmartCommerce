from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session
from jwt.exceptions import InvalidTokenError

from app.database import get_db

from app.repositories.user_repository import (
    get_user_by_id
)

from app.utils.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired access token",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    try:

        payload = decode_access_token(token)

        user_id = int(payload["sub"])

    except (
        InvalidTokenError,
        ValueError,
        KeyError,
        TypeError
    ):

        raise credentials_exception from None

    user = get_user_by_id(db, user_id)

    if user is None:

        raise credentials_exception

    return user


def require_admin(
    current_user=Depends(get_current_user)
):

    if current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return current_user