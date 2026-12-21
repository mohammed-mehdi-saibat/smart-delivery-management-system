from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Identity,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from .enums import PrioriteColis, StatutColis

if TYPE_CHECKING:
    from app.features.clients_expediteurs.model import ClientExpediteur
    from app.features.destinataires.model import Destinataire
    from app.features.zones.model import Zone
    from app.features.livreurs.model import Livreur
    from app.features.historique_livraison.model import HistoriqueLivraison

statut_type = Enum(
    StatutColis,
    name="statut_colis",
    values_callable=lambda cls: [item.value for item in cls],
)
priorite_type = Enum(
    PrioriteColis,
    name="priorite_colis",
    values_callable=lambda cls: [item.value for item in cls],
)


class Colis(Base):
    __tablename__ = "colis"
    __table_args__ = (
        CheckConstraint(
            "poids > 0 AND poids < 'Infinity'::numeric", name="ck_colis_poids"
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    poids: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    statut: Mapped[StatutColis] = mapped_column(statut_type, nullable=False)
    priorite: Mapped[PrioriteColis] = mapped_column(priorite_type, nullable=False)
    ville_destination: Mapped[str] = mapped_column(String(100), nullable=False)
    id_livreur: Mapped[int | None] = mapped_column(
        ForeignKey("livreurs.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    id_client_expediteur: Mapped[int] = mapped_column(
        ForeignKey("clients_expediteurs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    id_destinataire: Mapped[int] = mapped_column(
        ForeignKey("destinataires.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_zone: Mapped[int] = mapped_column(
        ForeignKey("zones.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    livreur: Mapped[Livreur | None] = relationship(back_populates="colis")
    client_expediteur: Mapped[ClientExpediteur] = relationship(back_populates="colis")
    destinataire: Mapped[Destinataire] = relationship(back_populates="colis")
    zone: Mapped[Zone] = relationship(back_populates="colis")
    historique: Mapped[list[HistoriqueLivraison]] = relationship(
        back_populates="colis", cascade="all, delete", passive_deletes=True
    )
