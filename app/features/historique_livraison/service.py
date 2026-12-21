from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.features.colis.repository import ColisRepository
from app.shared.pagination import Page

from .mapper import to_response
from .repository import HistoriqueRepository
from .schemas import HistoriqueQuery, HistoriqueResponse


@dataclass
class HistoriqueService:
    repository: HistoriqueRepository
    colis: ColisRepository

    def list_page(
        self, colis_id: int, params: HistoriqueQuery
    ) -> Page[HistoriqueResponse]:
        if self.colis.get(colis_id) is None:
            raise NotFoundError("Colis introuvable.")
        rows, total = self.repository.list_page(colis_id, params)
        return Page[HistoriqueResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )
