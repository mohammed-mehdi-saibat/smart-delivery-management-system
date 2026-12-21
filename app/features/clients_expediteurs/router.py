from typing import Annotated

from fastapi import APIRouter, Query

from app.features.colis.dependencies import ServiceDep as ColisServiceDep
from app.features.colis.schemas import ColisQuery, ColisResponse
from app.shared.pagination import Page
from app.shared.responses import CONFLICT, NOT_FOUND, WRITE_ERRORS
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import (
    ClientExpediteurCreate,
    ClientExpediteurPatch,
    ClientExpediteurQuery,
    ClientExpediteurResponse,
)

router = APIRouter(prefix="/clients-expediteurs", tags=["Client expéditeur"])


@router.post("", status_code=201, summary="Créer un expéditeur", responses=CONFLICT)
def create_client_expediteur(
    data: ClientExpediteurCreate, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.create(data)


@router.get("", summary="Lister les clients expéditeurs")
def list_clients_expediteurs(
    params: Annotated[ClientExpediteurQuery, Query()], service: ServiceDep
) -> Page[ClientExpediteurResponse]:
    return service.list_page(params)


@router.get(
    "/{client_expediteur_id}", summary="Consulter un expéditeur", responses=NOT_FOUND
)
def get_client_expediteur(
    client_expediteur_id: Identifiant, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.get(client_expediteur_id)


@router.patch(
    "/{client_expediteur_id}", summary="Corriger un expéditeur", responses=WRITE_ERRORS
)
def update_client_expediteur(
    client_expediteur_id: Identifiant, data: ClientExpediteurPatch, service: ServiceDep
) -> ClientExpediteurResponse:
    return service.update(client_expediteur_id, data)


@router.delete(
    "/{client_expediteur_id}",
    status_code=204,
    summary="Supprimer un expéditeur",
    responses=WRITE_ERRORS,
)
def delete_client_expediteur(
    client_expediteur_id: Identifiant, service: ServiceDep
) -> None:
    service.delete(client_expediteur_id)


@router.get(
    "/{client_expediteur_id}/colis",
    summary="Consulter les colis de cet expéditeur",
    responses=NOT_FOUND,
)
def list_colis_expediteur(
    client_expediteur_id: Identifiant,
    params: Annotated[ColisQuery, Query()],
    service: ColisServiceDep,
) -> Page[ColisResponse]:
    return service.list_page(params, client_expediteur_id=client_expediteur_id)
