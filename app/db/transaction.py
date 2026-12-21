from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError


@contextmanager
def transaction(session: Session) -> Iterator[None]:
    try:
        with session.begin():
            yield
    except IntegrityError as exc:
        raise ConflictError(
            "Opération incompatible avec les données existantes."
        ) from exc
