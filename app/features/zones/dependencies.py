from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep

from .repository import ZoneRepository
from .service import ZoneService


def get_service(session: SessionDep) -> ZoneService:
    return ZoneService(ZoneRepository(session))


ServiceDep = Annotated[ZoneService, Depends(get_service)]
