from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.features.zones.model import Zone
from app.shared.pagination import fetch_page

from .model import Livreur
from .schemas import LivreurQuery


@dataclass
class LivreurRepository:
    session: Session

    def get(self, identifiant: int) -> Livreur | None:
        return self.session.get(Livreur, identifiant)

    def list_page(self, params: LivreurQuery) -> tuple[list[Livreur], int]:
        query = select(Livreur)
        if params.id_zone is not None:
            query = query.where(Livreur.id_zone == params.id_zone)
        if params.q:
            query = query.where(
                or_(
                    Livreur.nom.icontains(params.q, autoescape=True),
                    Livreur.prenom.icontains(params.q, autoescape=True),
                    Livreur.telephone.icontains(params.q, autoescape=True),
                    Livreur.vehicule.icontains(params.q, autoescape=True),
                    Livreur.zone.has(
                        or_(
                            Zone.nom.icontains(params.q, autoescape=True),
                            Zone.code_postal.icontains(params.q, autoescape=True),
                        )
                    ),
                )
            )
        return fetch_page(
            self.session, query, params, getattr(Livreur, params.sort_by), Livreur.id
        )

    def add(self, row: Livreur) -> None:
        self.session.add(row)
        self.session.flush()
