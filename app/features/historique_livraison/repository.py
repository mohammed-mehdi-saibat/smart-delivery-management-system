from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.pagination import fetch_page

from .model import HistoriqueLivraison
from .schemas import HistoriqueQuery


@dataclass
class HistoriqueRepository:
    session: Session

    def add(self, row: HistoriqueLivraison) -> None:
        self.session.add(row)
        self.session.flush()

    def list_page(
        self, colis_id: int, params: HistoriqueQuery
    ) -> tuple[list[HistoriqueLivraison], int]:
        query = select(HistoriqueLivraison).where(
            HistoriqueLivraison.id_colis == colis_id
        )
        return fetch_page(
            self.session,
            query,
            params,
            HistoriqueLivraison.date_changement,
            HistoriqueLivraison.id,
        )
