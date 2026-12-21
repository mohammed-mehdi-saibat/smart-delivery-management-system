from .model import Destinataire
from .schemas import DestinataireResponse


def to_response(row: Destinataire) -> DestinataireResponse:
    return DestinataireResponse(
        id=row.id,
        nom=row.nom,
        prenom=row.prenom,
        email=row.email,
        telephone=row.telephone,
        adresse=row.adresse,
    )
