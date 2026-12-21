from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import (
    DestinataireCreate,
    DestinatairePatch,
    DestinataireQuery,
    DestinataireResponse,
)

router = APIRouter(prefix="/destinataires", tags=["Destinataire"])


@router.post("", status_code=201)
def create_destinataire(
    data: DestinataireCreate, service: ServiceDep
) -> DestinataireResponse:
    return service.create(data)


@router.get("")
def list_destinataires(
    params: Annotated[DestinataireQuery, Query()], service: ServiceDep
) -> Page[DestinataireResponse]:
    return service.list_page(params)


@router.get("/{destinataire_id}")
def get_destinataire(
    destinataire_id: Identifiant, service: ServiceDep
) -> DestinataireResponse:
    return service.get(destinataire_id)


@router.patch("/{destinataire_id}")
def update_destinataire(
    destinataire_id: Identifiant, data: DestinatairePatch, service: ServiceDep
) -> DestinataireResponse:
    return service.update(destinataire_id, data)


@router.delete("/{destinataire_id}", status_code=204)
def delete_destinataire(destinataire_id: Identifiant, service: ServiceDep) -> None:
    service.delete(destinataire_id)
