from fastapi import FastAPI

from . import mock_data
from .core.exception_handlers import register_exception_handlers
from .core.exceptions import NotFoundError
from .core.logging import configure_logging
from .db import models  # Register relationships across feature modules.
from .features.clients_expediteurs.router import router as clients_router
from .features.destinataires.router import router as destinataires_router
from .features.livreurs.router import router as livreurs_router
from .features.zones.router import router as zones_router
from .schemas import (
    StatutColis,
    PrioriteColis,
    ColisResponse,
    ColisCreate,
    ColisPut,
    ColisPatch,
)

configure_logging()
COLIS_NOT_FOUND = "Colis introuvable."

app = FastAPI(
    title="Smart Delivery Management System",
    description="Smart Delivery Management System",
    version="0.1.0",
)


register_exception_handlers(app)
app.include_router(zones_router)
app.include_router(clients_router)
app.include_router(destinataires_router)
app.include_router(livreurs_router)


@app.get("/")
def read_root():
    return {"message": "Welcome To SDMS"}


@app.get("/health")
def check_health():
    return {"status": "Healthy"}


@app.get("/colis", response_model=list[ColisResponse])
def get_colis(
    statut: StatutColis | None = None,
    priorite: PrioriteColis | None = None,
    ville_destination: str | None = None,
):
    output = mock_data.colis

    if statut is not None:
        output = [colis for colis in output if colis["statut"] == statut]

    if priorite is not None:
        output = [colis for colis in output if colis["priorite"] == priorite]

    if ville_destination is not None:
        output = [
            colis for colis in output if colis["ville_destination"] == ville_destination
        ]

    return output


@app.get("/colis/{colis_id}", response_model=ColisResponse)
def get_colis_by_id(colis_id: int):
    for colis in mock_data.colis:
        if colis["id"] == colis_id:
            return colis
    raise NotFoundError(COLIS_NOT_FOUND)


@app.post("/colis", response_model=ColisResponse, status_code=201)
def create_colis(colis: ColisCreate) -> dict:
    new_colis = {
        "id": max((c["id"] for c in mock_data.colis), default=0) + 1,
        **colis.model_dump(mode="json"),
        "statut": StatutColis.CREE.value,
    }

    mock_data.colis.append(new_colis)

    return new_colis


@app.put("/colis/{colis_id}", response_model=ColisResponse, status_code=200)
def put_colis(colis_id: int, colis: ColisPut) -> dict:
    for index, c in enumerate(mock_data.colis):
        if c["id"] == colis_id:
            updated_colis = {**c, **colis.model_dump(mode="json")}

            mock_data.colis[index] = updated_colis

            return updated_colis

    raise NotFoundError(COLIS_NOT_FOUND)


@app.patch("/colis/{colis_id}", response_model=ColisResponse, status_code=200)
def patch_colis(colis_id: int, colis: ColisPatch) -> dict:
    for index, c in enumerate(mock_data.colis):
        if c["id"] == colis_id:
            changes = colis.model_dump(mode="json", exclude_unset=True)
            updated_colis = {**c, **changes}

            mock_data.colis[index] = updated_colis

            return updated_colis

    raise NotFoundError(COLIS_NOT_FOUND)
