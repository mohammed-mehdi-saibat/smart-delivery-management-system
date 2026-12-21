from .model import ClientExpediteur
from .schemas import ClientExpediteurResponse


def to_response(row: ClientExpediteur) -> ClientExpediteurResponse:
    return ClientExpediteurResponse(
        id=row.id,
        nom=row.nom,
        prenom=row.prenom,
        email=row.email,
        telephone=row.telephone,
        adresse=row.adresse,
    )
