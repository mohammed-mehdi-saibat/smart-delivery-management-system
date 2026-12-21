from .model import HistoriqueLivraison
from .schemas import HistoriqueResponse


def to_response(row: HistoriqueLivraison) -> HistoriqueResponse:
    return HistoriqueResponse(
        id=row.id,
        id_colis=row.id_colis,
        statut=row.statut,
        date_changement=row.date_changement,
        commentaire=row.commentaire,
    )
