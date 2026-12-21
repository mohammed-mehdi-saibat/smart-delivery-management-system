from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.features.colis.repository import ColisRepository

from .repository import HistoriqueRepository
from .service import HistoriqueService


def get_service(session: SessionDep) -> HistoriqueService:
    return HistoriqueService(HistoriqueRepository(session), ColisRepository(session))


ServiceDep = Annotated[HistoriqueService, Depends(get_service)]
