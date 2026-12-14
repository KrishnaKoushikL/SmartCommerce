from sqlalchemy import func, select


def fetch_page(db, model, filters, page, page_size):
    """One snapshot for rows and total. Empty offsets need a separate count."""
    rows = db.execute(
        select(model, func.count().over()).where(*filters)
        .order_by(model.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    if rows:
        return [row[0] for row in rows], rows[0][1]
    total = db.scalar(select(func.count(model.id)).where(*filters)) if page > 1 else 0
    return [], total
