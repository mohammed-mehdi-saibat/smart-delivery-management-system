from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.responses import NOT_FOUND
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import HistoriqueQuery, HistoriqueResponse

router = APIRouter(prefix="/colis", tags=["Historique de livraison"])


@router.get(
    "/{colis_id}/historique",
    summary="Consulter l’historique chronologique",
    responses=NOT_FOUND,
)
def get_historique(
    colis_id: Identifiant,
    params: Annotated[HistoriqueQuery, Query()],
    service: ServiceDep,
) -> Page[HistoriqueResponse]:
    return service.list_page(colis_id, params)
