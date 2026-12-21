from .model import Colis
from .schemas import ColisResponse, SuiviColis


def to_suivi(row: Colis) -> SuiviColis:
    return SuiviColis(id=row.id, statut=row.statut, date_creation=row.date_creation)


def to_response(row: Colis) -> ColisResponse:
    return ColisResponse(
        id=row.id,
        description=row.description,
        poids=row.poids,
        statut=row.statut,
        priorite=row.priorite,
        ville_destination=row.ville_destination,
        id_livreur=row.id_livreur,
        id_client_expediteur=row.id_client_expediteur,
        id_destinataire=row.id_destinataire,
        id_zone=row.id_zone,
        date_creation=row.date_creation,
    )
