from enum import Enum
from pydantic import BaseModel, Field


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


class ColisResponse(BaseModel):
    id: int = Field(gt=0)
    description: str = Field(min_length=1, max_length=255)
    poids: float = Field(gt=0)
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: str = Field(min_length=1, max_length=100)

class ColisCreate(BaseModel):
    description: str = Field(min_length=1, max_length=255)
    poids: float = Field(gt=0)
    priorite: PrioriteColis = PrioriteColis.NORMALE
    ville_destination: str = Field(min_length=1, max_length=100)

class ColisPut(BaseModel):
    description: str = Field(min_length=1, max_length=255)
    poids: float = Field(gt=0)
    priorite: PrioriteColis
    ville_destination: str = Field(min_length=1, max_length=100)

class ColisPatch(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=255)
    poids: float | None = Field(default=None, gt=0)
    priorite: PrioriteColis | None = None
    ville_destination: str | None = Field(default=None, min_length=1, max_length=100)