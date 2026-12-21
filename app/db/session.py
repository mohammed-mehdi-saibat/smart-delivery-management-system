from collections.abc import Iterator
from functools import cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings


@cache
def get_engine() -> Engine:
    return create_engine(
        Settings().database_url, pool_pre_ping=True, hide_parameters=True
    )


@cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine())


def get_session() -> Iterator[Session]:
    """Services own commits. Closing rolls back any unfinished transaction."""
    factory = get_session_factory()
    with factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
