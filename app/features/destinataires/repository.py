from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.pagination import fetch_page
from .model import Destinataire
from .schemas import DestinataireQuery


@dataclass
class DestinataireRepository:
    session: Session

    def get(self, identifiant: int) -> Destinataire | None:
        return self.session.get(Destinataire, identifiant)

    def list_page(self, params: DestinataireQuery) -> tuple[list[Destinataire], int]:
        query = select(Destinataire)
        return fetch_page(
            self.session,
            query,
            params,
            getattr(Destinataire, params.sort_by),
            Destinataire.id,
        )

    def add(self, row: Destinataire) -> None:
        self.session.add(row)
        self.session.flush()

    def update(self, row: Destinataire, changes: dict[str, str]) -> None:
        for field, value in changes.items():
            setattr(row, field, value)
        self.session.flush()

    def delete(self, row: Destinataire) -> None:
        self.session.delete(row)
        self.session.flush()
