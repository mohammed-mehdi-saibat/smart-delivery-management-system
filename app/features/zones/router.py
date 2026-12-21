from typing import Annotated

from fastapi import APIRouter, Query

from app.shared.pagination import Page
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import ZoneCreate, ZoneQuery, ZoneResponse

router = APIRouter(prefix="/zones", tags=["Zone"])


@router.post("", status_code=201)
def create_zone(data: ZoneCreate, service: ServiceDep) -> ZoneResponse:
    return service.create(data)


@router.get("")
def list_zones(
    params: Annotated[ZoneQuery, Query()], service: ServiceDep
) -> Page[ZoneResponse]:
    return service.list_page(params)


@router.get("/{zone_id}")
def get_zone(zone_id: Identifiant, service: ServiceDep) -> ZoneResponse:
    return service.get(zone_id)
