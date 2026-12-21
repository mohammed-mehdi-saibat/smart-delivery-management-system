from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.pagination import fetch_page
from .model import Zone
from .schemas import ZoneQuery


@dataclass
class ZoneRepository:
    session: Session

    def get(self, identifiant: int) -> Zone | None:
        return self.session.get(Zone, identifiant)

    def list_page(self, params: ZoneQuery) -> tuple[list[Zone], int]:
        query = select(Zone)
        return fetch_page(
            self.session, query, params, getattr(Zone, params.sort_by), Zone.id
        )

    def add(self, row: Zone) -> None:
        self.session.add(row)
        self.session.flush()
