from sqlalchemy import inspect
from app.database import engine


def verify_tables():

    inspector = inspect(engine)

    tables = sorted(inspector.get_table_names())

    print("=" * 50)
    print("SMARTCOMMERCE DATABASE TABLES")
    print("=" * 50)

    for index, table in enumerate(tables, start=1):
        print(f"{index}. {table}")

    print("=" * 50)
    print(f"Total tables: {len(tables)}")
    print("=" * 50)


if __name__ == "__main__":
    verify_tables()