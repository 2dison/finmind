import os
from contextlib import contextmanager
from sqlalchemy import create_engine as sa_create_engine
from sqlalchemy.orm import sessionmaker, Session


def get_engine(db_url: str | None = None):
    url = db_url or os.getenv("DATABASE_URL", "sqlite:///finmind.db")
    return sa_create_engine(url, echo=False)


@contextmanager
def get_session(engine=None) -> Session:
    if engine is None:
        engine = get_engine()
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
