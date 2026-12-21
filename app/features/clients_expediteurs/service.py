import logging
from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.db.transaction import transaction
from app.shared.pagination import Page

from .mapper import to_response
from .model import ClientExpediteur
from .repository import ClientExpediteurRepository
from .schemas import (
    ClientExpediteurCreate,
    ClientExpediteurPatch,
    ClientExpediteurQuery,
    ClientExpediteurResponse,
)

logger = logging.getLogger(__name__)


@dataclass
class ClientExpediteurService:
    repository: ClientExpediteurRepository

    def _require(self, identifiant: int) -> ClientExpediteur:
        row = self.repository.get(identifiant)
        if row is None:
            raise NotFoundError("Client expéditeur introuvable.")
        return row

    def get(self, identifiant: int) -> ClientExpediteurResponse:
        return to_response(self._require(identifiant))

    def list_page(
        self, params: ClientExpediteurQuery
    ) -> Page[ClientExpediteurResponse]:
        rows, total = self.repository.list_page(params)
        return Page[ClientExpediteurResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )

    def create(self, data: ClientExpediteurCreate) -> ClientExpediteurResponse:
        with transaction(self.repository.session):
            row = ClientExpediteur(**data.model_dump())
            self.repository.add(row)
            result = to_response(row)
        logger.info("Création client_expediteur id=%s", result.id)
        return result

    def update(
        self, identifiant: int, data: ClientExpediteurPatch
    ) -> ClientExpediteurResponse:
        changes = data.model_dump(exclude_unset=True)
        with transaction(self.repository.session):
            row = self._require(identifiant)
            self.repository.update(row, changes)
            result = to_response(row)
        if changes:
            logger.info("Correction client_expediteur id=%s", identifiant)
        return result

    def delete(self, identifiant: int) -> None:
        with transaction(self.repository.session):
            self.repository.delete(self._require(identifiant))
        logger.info("Suppression client_expediteur id=%s", identifiant)
