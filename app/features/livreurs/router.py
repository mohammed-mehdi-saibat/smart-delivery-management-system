from typing import Annotated

from fastapi import APIRouter, Query

from app.features.colis.dependencies import ServiceDep as ColisServiceDep
from app.features.colis.schemas import ColisLivreurQuery, ColisResponse
from app.shared.pagination import Page
from app.shared.responses import NOT_FOUND, WRITE_ERRORS
from app.shared.schemas import Identifiant

from .dependencies import ServiceDep
from .schemas import LivreurCreate, LivreurQuery, LivreurResponse

router = APIRouter(prefix="/livreurs", tags=["Livreur"])


@router.post("", status_code=201, summary="Créer un livreur", responses=WRITE_ERRORS)
def create_livreur(data: LivreurCreate, service: ServiceDep) -> LivreurResponse:
    return service.create(data)


@router.get("", summary="Lister les livreurs")
def list_livreurs(
    params: Annotated[LivreurQuery, Query()], service: ServiceDep
) -> Page[LivreurResponse]:
    return service.list_page(params)


@router.get("/{livreur_id}", summary="Consulter un livreur", responses=NOT_FOUND)
def get_livreur(livreur_id: Identifiant, service: ServiceDep) -> LivreurResponse:
    return service.get(livreur_id)


@router.get(
    "/{livreur_id}/colis",
    summary="Consulter les colis du livreur par priorité",
    responses=NOT_FOUND,
)
def list_colis_livreur(
    livreur_id: Identifiant,
    params: Annotated[ColisLivreurQuery, Query()],
    service: ColisServiceDep,
) -> Page[ColisResponse]:
    return service.list_page(params, livreur_id=livreur_id)
