from typing import Literal

from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant, Requete, Texte


class ZoneCreate(Requete):
    nom: Texte
    code_postal: Texte


class ZoneResponse(ZoneCreate):
    id: Identifiant


class ZoneQuery(Pagination):
    sort_by: Literal["id", "nom", "code_postal"] = "id"
