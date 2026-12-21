from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.pagination import fetch_page

from .model import Colis
from .schemas import ColisLivreurQuery, ColisQuery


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
