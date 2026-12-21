from typing import Annotated

from pydantic import MISSING, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Identifiant = Annotated[int, Field(gt=0, le=2147483647)]
Texte = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$")
]


class Requete(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Contact(Requete):
    nom: Texte
    prenom: Texte
    email: EmailStr
    telephone: Texte
    adresse: Texte


class ContactPatch(Requete):
    nom: Texte | MISSING = MISSING
    prenom: Texte | MISSING = MISSING
    email: EmailStr | MISSING = MISSING
    telephone: Texte | MISSING = MISSING
    adresse: Texte | MISSING = MISSING
