from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Identity, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.features.colis.model import Colis
    from app.features.zones.model import Zone


class Livreur(Base):
    __tablename__ = "livreurs"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, nullable=False)
    nom: Mapped[str] = mapped_column(nullable=False)
    prenom: Mapped[str] = mapped_column(nullable=False)
    telephone: Mapped[str] = mapped_column(nullable=False)
    vehicule: Mapped[str] = mapped_column(nullable=False)
    id_zone: Mapped[int] = mapped_column(
        ForeignKey("zones.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    zone: Mapped[Zone] = relationship(back_populates="livreurs")
    colis: Mapped[list[Colis]] = relationship(
        back_populates="livreur", passive_deletes="all"
    )
