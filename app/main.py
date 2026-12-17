from fastapi import FastAPI, HTTPException
from . import mock_data
from .schemas import StatutColis, PrioriteColis, ColisResponse

app = FastAPI(
    title="Smart Delivery Management System",
    description="Smart Delivery Management System",
    version="0.1.0",
)


@app.get("/")
def read_root():
    return {"message": "Welcome To SDMS"}


@app.get("/health")
def check_health():
    return {"status": "Healthy"}


@app.get("/colis", response_model=list[ColisResponse])
def get_colis(statut: StatutColis | None = None, priorite: PrioriteColis | None = None, ville_destination: str | None = None):
    output = mock_data.colis

    if statut is not None:
        output = [colis for colis in output if colis["statut"] == statut]

    if priorite is not None:
        output = [colis for colis in output if colis["priorite"] == priorite]

    if ville_destination is not None:
        output = [colis for colis in output if colis["ville_destination"] == ville_destination]

    return output


@app.get("/colis/{colis_id}", response_model=ColisResponse)
def get_colis_by_id(colis_id: int):
    for colis in mock_data.colis:
        if colis["id"] == colis_id:
            return colis
    raise HTTPException(status_code=404, detail="Colis non trouvee!")
