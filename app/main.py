from fastapi import FastAPI, HTTPException
from . import mock_data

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


@app.get("/colis")
def get_colis(statut: str | None = None, priorite: str | None = None):
    output = mock_data.colis

    if statut is not None:
        output = [colis for colis in output if colis["statut"] == statut]

    if priorite is not None:
        output = [colis for colis in output if colis["priorite"] == priorite]

    return output


@app.get("/colis/{colis_id}")
def get_colis_by_id(colis_id: int):
    for colis in mock_data.colis:
        if colis["id"] == colis_id:
            return colis
    raise HTTPException(status_code=404, detail="Colis non trouvee!")
