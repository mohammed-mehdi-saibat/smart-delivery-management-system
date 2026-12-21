from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.shared.pagination import fetch_page
from .model import ClientExpediteur
from .schemas import ClientExpediteurQuery


@dataclass
class ClientExpediteurRepository:
    session: Session

    def get(self, identifiant: int) -> ClientExpediteur | None:
        return self.session.get(ClientExpediteur, identifiant)

    def list_page(
        self, params: ClientExpediteurQuery
    ) -> tuple[list[ClientExpediteur], int]:
        query = select(ClientExpediteur)
        if params.q:
            query = query.where(
                or_(
                    ClientExpediteur.nom.icontains(params.q, autoescape=True),
                    ClientExpediteur.prenom.icontains(params.q, autoescape=True),
                    ClientExpediteur.telephone.icontains(params.q, autoescape=True),
                    ClientExpediteur.email.icontains(params.q, autoescape=True),
                    ClientExpediteur.adresse.icontains(params.q, autoescape=True),
                )
            )
        return fetch_page(
            self.session,
            query,
            params,
            getattr(ClientExpediteur, params.sort_by),
            ClientExpediteur.id,
        )

    def add(self, row: ClientExpediteur) -> None:
        self.session.add(row)
        self.session.flush()

    def update(self, row: ClientExpediteur, changes: dict[str, str]) -> None:
        for field, value in changes.items():
            setattr(row, field, value)
        self.session.flush()

    def delete(self, row: ClientExpediteur) -> None:
        self.session.delete(row)
        self.session.flush()
