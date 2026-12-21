from enum import Enum
from typing import Annotated

from pydantic import MISSING, BaseModel, ConfigDict, Field


class StatutColis(str, Enum):
    CREE = "cree"
    COLLECTE = "collecte"
    EN_STOCK = "en_stock"
    EN_TRANSIT = "en_transit"
    LIVRE = "livre"


class PrioriteColis(str, Enum):
    BASSE = "basse"
    NORMALE = "normale"
    HAUTE = "haute"


Description = Annotated[str, Field(min_length=1, max_length=255, pattern=r"\S")]
VilleDestination = Annotated[str, Field(min_length=1, max_length=100, pattern=r"\S")]
Poids = Annotated[float, Field(gt=0, allow_inf_nan=False)]


class ColisResponse(BaseModel):
    id: int = Field(gt=0)
    description: Description
    poids: Poids
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: VilleDestination


class ColisPut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Description
    poids: Poids
    priorite: PrioriteColis
    ville_destination: VilleDestination


class ColisCreate(ColisPut):
    priorite: PrioriteColis = PrioriteColis.NORMALE


class ColisPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Description | MISSING = MISSING
    poids: Poids | MISSING = MISSING
    priorite: PrioriteColis | MISSING = MISSING
    ville_destination: VilleDestination | MISSING = MISSING
