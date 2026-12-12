from sqlalchemy import text
from app.database import engine


def check_connection():

    with engine.connect() as connection:

        database = connection.execute(
            text("SELECT current_database()")
        ).scalar()

        version = connection.execute(
            text("SELECT version()")
        ).scalar()

        print("=" * 50)
        print("SMARTCOMMERCE DATABASE")
        print("=" * 50)

        print("Status   : CONNECTED")
        print("Database :", database)
        print("Version  :", version)

        print("=" * 50)
        print("DATABASE CONNECTION SUCCESSFUL")


if __name__ == "__main__":
    check_connection()