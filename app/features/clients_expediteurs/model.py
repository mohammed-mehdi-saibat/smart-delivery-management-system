from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Identity
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.features.colis.model import Colis


class ClientExpediteur(Base):
    __tablename__ = "clients_expediteurs"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, nullable=False)
    nom: Mapped[str] = mapped_column(nullable=False)
    prenom: Mapped[str] = mapped_column(nullable=False)
    email: Mapped[str] = mapped_column(nullable=False)
    telephone: Mapped[str] = mapped_column(nullable=False)
    adresse: Mapped[str] = mapped_column(nullable=False)

    colis: Mapped[list[Colis]] = relationship(
        back_populates="client_expediteur", passive_deletes="all"
    )
