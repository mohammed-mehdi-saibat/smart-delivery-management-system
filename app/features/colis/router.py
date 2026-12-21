from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.schemas import Identifiant

from .decimal_route import DecimalRoute
from .dependencies import ServiceDep
from .schemas import ColisCreate, ColisPatch, ColisPut, ColisQuery, ColisResponse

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
