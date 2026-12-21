from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep

from .repository import ClientExpediteurRepository
from .service import ClientExpediteurService


def get_service(session: SessionDep) -> ClientExpediteurService:
    return ClientExpediteurService(ClientExpediteurRepository(session))


ServiceDep = Annotated[ClientExpediteurService, Depends(get_service)]
