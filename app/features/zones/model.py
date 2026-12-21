from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Identity
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.features.colis.model import Colis
    from app.features.livreurs.model import Livreur


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, nullable=False)
    nom: Mapped[str] = mapped_column(nullable=False)
    code_postal: Mapped[str] = mapped_column(nullable=False)

    livreurs: Mapped[list[Livreur]] = relationship(
        back_populates="zone", passive_deletes="all"
    )
    colis: Mapped[list[Colis]] = relationship(
        back_populates="zone", passive_deletes="all"
    )
