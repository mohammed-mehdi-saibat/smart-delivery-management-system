from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.schemas import Identifiant

from .decimal_route import DecimalRoute
from .dependencies import ServiceDep
from .schemas import (
    AffectationLivreur,
    ChangementStatut,
    ColisCreate,
    ColisPatch,
    ColisPut,
    ColisQuery,
    ColisResponse,
    SuiviColis,
)

router = APIRouter(prefix="/colis", tags=["Colis"], route_class=DecimalRoute)


@router.post("", status_code=201)
def create_colis(data: ColisCreate, service: ServiceDep) -> ColisResponse:
    return service.create(data)


@router.get("")
def get_colis(
    params: Annotated[ColisQuery, Query()], service: ServiceDep
) -> Page[ColisResponse]:
    return service.list_page(params)


@router.get("/{colis_id}")
def get_colis_by_id(colis_id: Identifiant, service: ServiceDep) -> ColisResponse:
    return service.get(colis_id)


@router.get(
    "/{colis_id}/suivi", description="Suivi par identifiant, sans authentification."
)
def suivre_colis(colis_id: Identifiant, service: ServiceDep) -> SuiviColis:
    return service.suivi(colis_id)


@router.patch("/{colis_id}/livreur")
def affecter_livreur(
    colis_id: Identifiant, data: AffectationLivreur, service: ServiceDep
) -> ColisResponse:
    return service.assign_driver(colis_id, data.id_livreur)


@router.patch(
    "/{colis_id}/statut",
    description="Vérifie l’affectation du livreur sans authentifier son identité.",
)
def changer_statut(
    colis_id: Identifiant, data: ChangementStatut, service: ServiceDep
) -> ColisResponse:
    return service.change_status(colis_id, data)


@router.put("/{colis_id}")
def put_colis(
    colis_id: Identifiant, data: ColisPut, service: ServiceDep
) -> ColisResponse:
    return service.update(colis_id, data)


@router.patch("/{colis_id}")
def patch_colis(
    colis_id: Identifiant, data: ColisPatch, service: ServiceDep
) -> ColisResponse:
    return service.update(colis_id, data)


@router.delete(
    "/{colis_id}",
    status_code=204,
    description="Supprime définitivement le colis et son historique de livraison.",
)
def delete_colis(colis_id: Identifiant, service: ServiceDep) -> None:
    service.delete(colis_id)
