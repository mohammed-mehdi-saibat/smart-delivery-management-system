from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.responses import CONFLICT, NOT_FOUND, WRITE_ERRORS
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import (
    DestinataireCreate,
    DestinatairePatch,
    DestinataireQuery,
    DestinataireResponse,
)

router = APIRouter(prefix="/destinataires", tags=["Destinataire"])


@router.post("", status_code=201, summary="Créer un destinataire", responses=CONFLICT)
def create_destinataire(
    data: DestinataireCreate, service: ServiceDep
) -> DestinataireResponse:
    return service.create(data)


@router.get("", summary="Lister les destinataires")
def list_destinataires(
    params: Annotated[DestinataireQuery, Query()], service: ServiceDep
) -> Page[DestinataireResponse]:
    return service.list_page(params)


@router.get(
    "/{destinataire_id}", summary="Consulter un destinataire", responses=NOT_FOUND
)
def get_destinataire(
    destinataire_id: Identifiant, service: ServiceDep
) -> DestinataireResponse:
    return service.get(destinataire_id)


@router.patch(
    "/{destinataire_id}", summary="Corriger un destinataire", responses=WRITE_ERRORS
)
def update_destinataire(
    destinataire_id: Identifiant, data: DestinatairePatch, service: ServiceDep
) -> DestinataireResponse:
    return service.update(destinataire_id, data)


@router.delete(
    "/{destinataire_id}",
    status_code=204,
    summary="Supprimer un destinataire",
    responses=WRITE_ERRORS,
)
def delete_destinataire(destinataire_id: Identifiant, service: ServiceDep) -> None:
    service.delete(destinataire_id)
