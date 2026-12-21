from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep

from .repository import DestinataireRepository
from .service import DestinataireService


def get_service(session: SessionDep) -> DestinataireService:
    return DestinataireService(DestinataireRepository(session))


ServiceDep = Annotated[DestinataireService, Depends(get_service)]
