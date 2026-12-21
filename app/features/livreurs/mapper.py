from .model import Livreur
from .schemas import LivreurResponse


def to_response(row: Livreur) -> LivreurResponse:
    return LivreurResponse(
        id=row.id,
        nom=row.nom,
        prenom=row.prenom,
        telephone=row.telephone,
        vehicule=row.vehicule,
        id_zone=row.id_zone,
    )
