from __future__ import annotations

from datetime import datetime

from sqlalchemy import Identity, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.features.colis.enums import StatutColis
from app.features.colis.model import Colis, statut_type


class HistoriqueLivraison(Base):
    __tablename__ = "historique_livraison"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, nullable=False)
    id_colis: Mapped[int] = mapped_column(
        ForeignKey("colis.id", ondelete="CASCADE"), nullable=False, index=True
    )
    statut: Mapped[StatutColis] = mapped_column(statut_type, nullable=False)
    date_changement: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    commentaire: Mapped[str | None] = mapped_column(nullable=True)

    colis: Mapped[Colis] = relationship(back_populates="historique")
