import logging
from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.db.transaction import transaction
from app.shared.pagination import Page

from .mapper import to_response
from .model import Zone
from .repository import ZoneRepository
from .schemas import ZoneCreate, ZoneQuery, ZoneResponse

logger = logging.getLogger(__name__)


@dataclass
class ZoneService:
    repository: ZoneRepository

    def get(self, identifiant: int) -> ZoneResponse:
        row = self.repository.get(identifiant)
        if row is None:
            raise NotFoundError("Zone introuvable.")
        return to_response(row)

    def list_page(self, params: ZoneQuery) -> Page[ZoneResponse]:
        rows, total = self.repository.list_page(params)
        return Page[ZoneResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )

    def create(self, data: ZoneCreate) -> ZoneResponse:
        with transaction(self.repository.session):
            row = Zone(**data.model_dump())
            self.repository.add(row)
            result = to_response(row)
        logger.info("Création zone id=%s", result.id)
        return result
