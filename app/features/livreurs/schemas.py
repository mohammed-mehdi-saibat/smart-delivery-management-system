from typing import Literal

from pydantic import Field

from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant, Requete, Texte


class LivreurCreate(Requete):
    nom: Texte
    prenom: Texte
    telephone: Texte
    vehicule: Texte
    id_zone: Identifiant = Field(strict=True)


class LivreurResponse(LivreurCreate):
    id: Identifiant


class LivreurQuery(Pagination):
    sort_by: Literal["id", "nom", "prenom", "id_zone"] = "id"
    q: Texte | None = None
    id_zone: Identifiant | None = None
