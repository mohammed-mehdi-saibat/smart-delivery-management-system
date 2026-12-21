from .model import Zone
from .schemas import ZoneResponse


def to_response(row: Zone) -> ZoneResponse:
    return ZoneResponse(
        id=row.id,
        nom=row.nom,
        code_postal=row.code_postal,
    )
