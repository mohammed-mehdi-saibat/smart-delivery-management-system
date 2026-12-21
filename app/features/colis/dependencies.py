from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.features.clients_expediteurs.repository import ClientExpediteurRepository
from app.features.destinataires.repository import DestinataireRepository
from app.features.historique_livraison.repository import HistoriqueRepository
from app.features.livreurs.repository import LivreurRepository
from app.features.zones.repository import ZoneRepository

from .repository import ColisRepository
from .service import ColisService


def get_service(session: SessionDep) -> ColisService:
    return ColisService(
        repository=ColisRepository(session),
        clients=ClientExpediteurRepository(session),
        destinataires=DestinataireRepository(session),
        zones=ZoneRepository(session),
        livreurs=LivreurRepository(session),
        historique=HistoriqueRepository(session),
    )


ServiceDep = Annotated[ColisService, Depends(get_service)]
