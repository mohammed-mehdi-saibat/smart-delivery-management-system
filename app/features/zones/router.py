from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.responses import CONFLICT, NOT_FOUND
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import ZoneCreate, ZoneQuery, ZoneResponse

router = APIRouter(prefix="/zones", tags=["Zone"])


@router.post("", status_code=201, summary="Créer une zone", responses=CONFLICT)
def create_zone(data: ZoneCreate, service: ServiceDep) -> ZoneResponse:
    return service.create(data)


@router.get("", summary="Lister les zones")
def list_zones(
    params: Annotated[ZoneQuery, Query()], service: ServiceDep
) -> Page[ZoneResponse]:
    return service.list_page(params)


@router.get("/{zone_id}", summary="Consulter une zone", responses=NOT_FOUND)
def get_zone(zone_id: Identifiant, service: ServiceDep) -> ZoneResponse:
    return service.get(zone_id)
