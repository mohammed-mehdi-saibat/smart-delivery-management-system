from dataclasses import dataclass

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session

from app.features.clients_expediteurs.model import ClientExpediteur
from app.features.destinataires.model import Destinataire
from app.shared.pagination import fetch_page

from .model import Colis
from .schemas import ColisLivreurQuery, ColisQuery


def _keyword_filter(q: str) -> ColumnElement[bool]:
    matches = [
        Colis.description.icontains(q, autoescape=True),
        Colis.ville_destination.icontains(q, autoescape=True),
        Colis.client_expediteur.has(
            or_(
                ClientExpediteur.nom.icontains(q, autoescape=True),
                ClientExpediteur.prenom.icontains(q, autoescape=True),
            )
        ),
        Colis.destinataire.has(
            or_(
                Destinataire.nom.icontains(q, autoescape=True),
                Destinataire.prenom.icontains(q, autoescape=True),
            )
        ),
    ]
    if len(q) <= 10 and q.isdecimal() and 0 < int(q) <= 2147483647:
        matches.append(Colis.id == int(q))
    return or_(*matches)


@dataclass
class ColisRepository:
    session: Session

    def get(self, identifiant: int, *, lock: bool = False) -> Colis | None:
        return self.session.get(Colis, identifiant, with_for_update=lock)

    def list_page(
        self,
        params: ColisQuery | ColisLivreurQuery,
        *,
        livreur_id: int | None = None,
        client_expediteur_id: int | None = None,
    ) -> tuple[list[Colis], int]:
        query = select(Colis)
        if livreur_id is not None:
            query = query.where(Colis.id_livreur == livreur_id)
        if client_expediteur_id is not None:
            query = query.where(Colis.id_client_expediteur == client_expediteur_id)
        if params.q:
            query = query.where(_keyword_filter(params.q))
        for field in ("statut", "priorite", "ville_destination", "id_zone"):
            value = getattr(params, field, None)
            if value is not None:
                query = query.where(getattr(Colis, field) == value)
        return fetch_page(
            self.session, query, params, getattr(Colis, params.sort_by), Colis.id
        )

    def add(self, row: Colis) -> None:
        self.session.add(row)
        self.session.flush()
        self.session.refresh(row)

    def update(self, row: Colis, changes: dict[str, object]) -> None:
        for field, value in changes.items():
            setattr(row, field, value)
        self.session.flush()
        self.session.refresh(row)

    def delete(self, row: Colis) -> None:
        self.session.delete(row)
        self.session.flush()
