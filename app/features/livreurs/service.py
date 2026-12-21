import logging
from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.db.transaction import transaction
from app.features.zones.repository import ZoneRepository
from app.shared.pagination import Page

from .mapper import to_response
from .model import Livreur
from .repository import LivreurRepository
from .schemas import LivreurCreate, LivreurQuery, LivreurResponse

logger = logging.getLogger(__name__)


@dataclass
class LivreurService:
    repository: LivreurRepository
    zones: ZoneRepository

    def get(self, identifiant: int) -> LivreurResponse:
        row = self.repository.get(identifiant)
        if row is None:
            raise NotFoundError("Livreur introuvable.")
        return to_response(row)

    def list_page(self, params: LivreurQuery) -> Page[LivreurResponse]:
        rows, total = self.repository.list_page(params)
        return Page[LivreurResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )

    def create(self, data: LivreurCreate) -> LivreurResponse:
        with transaction(self.repository.session):
            if self.zones.get(data.id_zone) is None:
                raise NotFoundError("Zone introuvable.")
            row = Livreur(**data.model_dump())
            self.repository.add(row)
            result = to_response(row)
        logger.info("Création livreur id=%s", result.id)
        return result
