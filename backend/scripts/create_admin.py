from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.user import User
from app.schemas.user import UserCreate

from app.repositories.user_repository import (
    get_user_by_email
)

from app.utils.security import hash_password


def create_admin():

    print("=" * 50)
    print("SMARTCOMMERCE ADMIN CREATION")
    print("=" * 50)

    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()
    password = getpass("Enter admin password: ")
    confirm_password = getpass("Confirm password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    try:
        data = UserCreate(
            name=name,
            email=email,
            password=password
        )

    except ValidationError:
        print("Invalid name, email or password.")
        return

    db = SessionLocal()

    try:

        existing_user = get_user_by_email(
            db,
            data.email
        )

        if existing_user:
            print("Email already registered.")
            return

        admin = User(
            name=data.name,
            email=data.email.lower(),
            password_hash=hash_password(data.password),
            role="admin"
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("=" * 50)
        print("ADMIN CREATED SUCCESSFULLY")
        print(f"Admin ID: {admin.id}")
        print(f"Name: {admin.name}")
        print(f"Email: {admin.email}")
        print(f"Role: {admin.role}")
        print("=" * 50)

    except IntegrityError:

        db.rollback()
        print("Unable to create administrator.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    create_admin()