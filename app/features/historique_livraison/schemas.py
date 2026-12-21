from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.features.colis.enums import StatutColis
from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant


class HistoriqueResponse(BaseModel):
    id: Identifiant
    id_colis: Identifiant
    statut: StatutColis
    date_changement: datetime
    commentaire: str | None


class HistoriqueQuery(Pagination):
    order: Literal["asc"] = "asc"
