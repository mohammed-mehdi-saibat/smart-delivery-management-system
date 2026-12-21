from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str


NOT_FOUND = {
    404: {"model": ErrorResponse, "description": "Ressource ou référence introuvable"}
}
CONFLICT = {
    409: {
        "model": ErrorResponse,
        "description": "Conflit avec les données ou le statut actuel",
    }
}
WRITE_ERRORS = NOT_FOUND | CONFLICT
