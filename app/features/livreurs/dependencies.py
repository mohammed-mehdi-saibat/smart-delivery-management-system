from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.features.zones.repository import ZoneRepository

from .repository import LivreurRepository
from .service import LivreurService


def get_service(session: SessionDep) -> LivreurService:
    return LivreurService(LivreurRepository(session), ZoneRepository(session))


ServiceDep = Annotated[LivreurService, Depends(get_service)]
