import logging
from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.db.transaction import transaction
from app.shared.pagination import Page

from .mapper import to_response
from .model import Destinataire
from .repository import DestinataireRepository
from .schemas import (
    DestinataireCreate,
    DestinatairePatch,
    DestinataireQuery,
    DestinataireResponse,
)

logger = logging.getLogger(__name__)


@dataclass
class DestinataireService:
    repository: DestinataireRepository

    def _require(self, identifiant: int) -> Destinataire:
        row = self.repository.get(identifiant)
        if row is None:
            raise NotFoundError("Destinataire introuvable.")
        return row

    def get(self, identifiant: int) -> DestinataireResponse:
        return to_response(self._require(identifiant))

    def list_page(self, params: DestinataireQuery) -> Page[DestinataireResponse]:
        rows, total = self.repository.list_page(params)
        return Page[DestinataireResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )

    def create(self, data: DestinataireCreate) -> DestinataireResponse:
        with transaction(self.repository.session):
            row = Destinataire(**data.model_dump())
            self.repository.add(row)
            result = to_response(row)
        logger.info("Création destinataire id=%s", result.id)
        return result

    def update(self, identifiant: int, data: DestinatairePatch) -> DestinataireResponse:
        changes = data.model_dump(exclude_unset=True)
        with transaction(self.repository.session):
            row = self._require(identifiant)
            self.repository.update(row, changes)
            result = to_response(row)
        if changes:
            logger.info("Correction destinataire id=%s", identifiant)
        return result

    def delete(self, identifiant: int) -> None:
        with transaction(self.repository.session):
            self.repository.delete(self._require(identifiant))
        logger.info("Suppression destinataire id=%s", identifiant)
