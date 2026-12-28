"""Insert a row only if its unique rule allows it, without ending the caller's transaction."""
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session


def insert_if_new(db: Session, model, **values) -> bool:
    """True if a row was added, False if one like it was already there. The caller commits."""
    dialect = postgresql if db.get_bind().dialect.name == "postgresql" else sqlite
    db.flush()  # anything the new row refers to must be in the database first
    insert = dialect.insert(model).values(**values).on_conflict_do_nothing()
    # Asks for the new row back: with PostgreSQL, rowcount doesn't say whether a row was added.
    return db.execute(insert.returning(model.id)).first() is not None
