import logging
from dataclasses import dataclass

from app.core.exceptions import ConflictError, NotFoundError
from app.db.transaction import transaction
from app.features.clients_expediteurs.repository import ClientExpediteurRepository
from app.features.destinataires.repository import DestinataireRepository
from app.features.historique_livraison.model import HistoriqueLivraison
from app.features.historique_livraison.repository import HistoriqueRepository
from app.features.livreurs.repository import LivreurRepository
from app.features.zones.repository import ZoneRepository
from app.shared.pagination import Page

from .enums import StatutColis
from .mapper import to_response
from .model import Colis
from .repository import ColisRepository
from .schemas import ColisCreate, ColisPatch, ColisPut, ColisQuery, ColisResponse

logger = logging.getLogger(__name__)


@dataclass
class ColisService:
    repository: ColisRepository
    clients: ClientExpediteurRepository
    destinataires: DestinataireRepository
    zones: ZoneRepository
    livreurs: LivreurRepository
    historique: HistoriqueRepository

    def _require(self, colis_id: int, *, lock: bool = False) -> Colis:
        row = self.repository.get(colis_id, lock=lock)
        if row is None:
            raise NotFoundError("Colis introuvable.")
        return row

    def _validate_references(
        self, data: ColisPut | ColisPatch, driver_id: int | None = None
    ) -> None:
        fields = data.model_fields_set
        if (
            "id_client_expediteur" in fields
            and self.clients.get(data.id_client_expediteur) is None
        ):
            raise NotFoundError("Client expéditeur introuvable.")
        if (
            "id_destinataire" in fields
            and self.destinataires.get(data.id_destinataire) is None
        ):
            raise NotFoundError("Destinataire introuvable.")
        if "id_zone" in fields:
            if self.zones.get(data.id_zone) is None:
                raise NotFoundError("Zone introuvable.")
            if driver_id is not None:
                driver = self.livreurs.get(driver_id)
                if driver is None or driver.id_zone != data.id_zone:
                    raise ConflictError("Zone incompatible avec le livreur affecté.")

    def create(self, data: ColisCreate) -> ColisResponse:
        with transaction(self.repository.session):
            self._validate_references(data)
            row = Colis(**data.model_dump(), statut=StatutColis.CREE, id_livreur=None)
            self.repository.add(row)
            self.historique.add(HistoriqueLivraison(id_colis=row.id, statut=row.statut))
            result = to_response(row)
        logger.info("Création colis id=%s", result.id)
        return result

    def get(self, colis_id: int) -> ColisResponse:
        return to_response(self._require(colis_id))

    def list_page(self, params: ColisQuery) -> Page[ColisResponse]:
        rows, total = self.repository.list_page(params)
        return Page[ColisResponse](
            items=[to_response(row) for row in rows],
            page=params.page,
            page_size=params.page_size,
            total=total,
        )

    def update(self, colis_id: int, data: ColisPut | ColisPatch) -> ColisResponse:
        changes = data.model_dump(exclude_unset=True)
        with transaction(self.repository.session):
            row = self._require(colis_id, lock=True)
            self._validate_references(data, row.id_livreur)
            if changes:
                self.repository.update(row, changes)
            result = to_response(row)
        if changes:
            logger.info("Correction colis id=%s", colis_id)
        return result

    def delete(self, colis_id: int) -> None:
        with transaction(self.repository.session):
            self.repository.delete(self._require(colis_id, lock=True))
        logger.info("Suppression colis id=%s", colis_id)
