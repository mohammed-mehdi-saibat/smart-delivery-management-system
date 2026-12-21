from typing import Literal

from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant, Contact, ContactPatch


class DestinataireCreate(Contact):
    pass


class DestinatairePatch(ContactPatch):
    pass


class DestinataireResponse(DestinataireCreate):
    id: Identifiant


class DestinataireQuery(Pagination):
    sort_by: Literal["id", "nom", "prenom"] = "id"
