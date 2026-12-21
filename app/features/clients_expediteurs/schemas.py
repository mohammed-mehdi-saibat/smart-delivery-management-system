from typing import Literal

from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant, Contact, ContactPatch, Texte


class ClientExpediteurCreate(Contact):
    pass


class ClientExpediteurPatch(ContactPatch):
    pass


class ClientExpediteurResponse(ClientExpediteurCreate):
    id: Identifiant


class ClientExpediteurQuery(Pagination):
    sort_by: Literal["id", "nom", "prenom"] = "id"
    q: Texte | None = None
