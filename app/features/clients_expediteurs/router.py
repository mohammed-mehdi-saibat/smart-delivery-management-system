from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import (
    ClientExpediteurCreate,
    ClientExpediteurPatch,
    ClientExpediteurQuery,
    ClientExpediteurResponse,
)

router = APIRouter(prefix="/clients-expediteurs", tags=["Client expéditeur"])


@router.post("", status_code=201)
def create_client_expediteur(
    data: ClientExpediteurCreate, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.create(data)


@router.get("")
def list_clients_expediteurs(
    params: Annotated[ClientExpediteurQuery, Query()], service: ServiceDep
) -> Page[ClientExpediteurResponse]:
    return service.list_page(params)


@router.get("/{client_expediteur_id}")
def get_client_expediteur(
    client_expediteur_id: Identifiant, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.get(client_expediteur_id)


@router.patch("/{client_expediteur_id}")
def update_client_expediteur(
    client_expediteur_id: Identifiant, data: ClientExpediteurPatch, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.update(client_expediteur_id, data)


@router.delete("/{client_expediteur_id}", status_code=204)
def delete_client_expediteur(
    client_expediteur_id: Identifiant, service: ServiceDep
) -> None:
    service.delete(client_expediteur_id)
