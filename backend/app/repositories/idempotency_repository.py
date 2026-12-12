from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from app.models.idempotency import IdempotencyKey


def get_idempotency_key(
    db: Session,
    user_id: int,
    request_key: str
):

    statement = select(IdempotencyKey).where(
        IdempotencyKey.user_id == user_id,
        IdempotencyKey.request_key == request_key
    )

    return db.scalar(statement)


def reserve_idempotency_key(
    db: Session,
    user_id: int,
    request_key: str,
    request_hash: str
):

    statement = (
        insert(IdempotencyKey)
        .values(
            user_id=user_id,
            request_key=request_key,
            request_hash=request_hash
        )
        .on_conflict_do_nothing(
            index_elements=[
                "user_id",
                "request_key"
            ]
        )
        .returning(IdempotencyKey.id)
    )

    record_id = db.execute(
        statement
    ).scalar_one_or_none()

    return record_id


def complete_idempotency_key(
    db: Session,
    record_id: int,
    order_id: int
):

    record = db.get(
        IdempotencyKey,
        record_id
    )

    if record is None:

        raise RuntimeError(
            "Idempotency record not found"
        )

    record.order_id = order_id

    db.flush()

    return record