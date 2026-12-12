from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.orm import Session

from app.database import get_db

from app.schemas.user import (
    UserCreate,
    UserResponse
)

from app.schemas.auth import Token

from app.services.auth_service import (
    register_user,
    authenticate_user
)

from app.dependencies import (
    get_current_user,
    require_admin
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    data: UserCreate,
    db: Session = Depends(get_db)
):

    return register_user(db, data)


@router.post(
    "/login",
    response_model=Token
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    return authenticate_user(
        db,
        form_data.username,
        form_data.password
    )


@router.get(
    "/me",
    response_model=UserResponse
)
def get_profile(
    current_user=Depends(get_current_user)
):

    return current_user


@router.get("/admin-check")
def admin_check(
    current_user=Depends(require_admin)
):

    return {
        "message": "Administrator access granted",
        "user_id": current_user.id
    }