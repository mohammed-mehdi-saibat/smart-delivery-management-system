from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import MISSING, BaseModel, Field

from app.shared.pagination import Pagination
from app.shared.schemas import Identifiant, Requete, Texte

from .enums import PrioriteColis, StatutColis

Description = Annotated[Texte, Field(max_length=255)]
VilleDestination = Annotated[Texte, Field(max_length=100)]
Reference = Annotated[Identifiant, Field(strict=True)]
Poids = Annotated[
    Decimal,
    Field(
        gt=0,
        le=Decimal("9999999.999"),
        max_digits=10,
        decimal_places=3,
        allow_inf_nan=False,
    ),
]


class ColisPut(Requete):
    description: Description
    poids: Poids
    priorite: PrioriteColis
    ville_destination: VilleDestination
    id_client_expediteur: Reference
    id_destinataire: Reference
    id_zone: Reference


class ColisCreate(ColisPut):
    priorite: PrioriteColis = PrioriteColis.NORMALE


class ColisPatch(Requete):
    description: Description | MISSING = MISSING
    poids: Poids | MISSING = MISSING
    priorite: PrioriteColis | MISSING = MISSING
    ville_destination: VilleDestination | MISSING = MISSING
    id_client_expediteur: Reference | MISSING = MISSING
    id_destinataire: Reference | MISSING = MISSING
    id_zone: Reference | MISSING = MISSING


class ColisResponse(ColisPut):
    id: Identifiant
    statut: StatutColis
    id_livreur: Identifiant | None
    date_creation: datetime


class AffectationLivreur(Requete):
    id_livreur: Reference


class ChangementStatut(Requete):
    id_livreur: Reference
    statut: StatutColis
    commentaire: Texte | None = None


class SuiviColis(BaseModel):
    id: Identifiant
    statut: StatutColis
    date_creation: datetime


class ColisLivreurQuery(Pagination):
    q: Texte | None = None
    priorite: PrioriteColis | None = None
    id_zone: Identifiant | None = None
    sort_by: Literal["priorite", "id", "date_creation"] = "priorite"
    order: Literal["asc", "desc"] = "desc"


class ColisQuery(Pagination):
    q: Texte | None = None
    statut: StatutColis | None = None
    priorite: PrioriteColis | None = None
    ville_destination: VilleDestination | None = None
    id_zone: Identifiant | None = None
    sort_by: Literal[
        "id", "date_creation", "poids", "priorite", "statut", "ville_destination"
    ] = "id"
