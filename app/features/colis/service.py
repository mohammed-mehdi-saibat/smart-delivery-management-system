import logging
from dataclasses import dataclass

from app.core.exceptions import ConflictError, NotFoundError
from app.db.transaction import transaction
from app.features.clients_expediteurs.repository import ClientExpediteurRepository
from app.features.destinataires.repository import DestinataireRepository
from app.features.historique_livraison.model import HistoriqueLivraison
from app.features.historique_livraison.repository import HistoriqueRepository
from app.features.livreurs.model import Livreur
from app.features.livreurs.repository import LivreurRepository
from app.features.zones.repository import ZoneRepository
from app.shared.pagination import Page

from .enums import StatutColis
from .mapper import to_response, to_suivi
from .model import Colis
from .repository import ColisRepository
from .schemas import (
    ChangementStatut,
    ColisCreate,
    ColisLivreurQuery,
    ColisPatch,
    ColisPut,
    ColisQuery,
    ColisResponse,
    SuiviColis,
)

logger = logging.getLogger(__name__)

STATUT_SUIVANT = {
    StatutColis.CREE: StatutColis.COLLECTE,
    StatutColis.COLLECTE: StatutColis.EN_STOCK,
    StatutColis.EN_STOCK: StatutColis.EN_TRANSIT,
    StatutColis.EN_TRANSIT: StatutColis.LIVRE,
}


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

    def suivi(self, colis_id: int) -> SuiviColis:
        return to_suivi(self._require(colis_id))

    def _require_livreur(self, livreur_id: int) -> Livreur:
        driver = self.livreurs.get(livreur_id)
        if driver is None:
            raise NotFoundError("Livreur introuvable.")
        return driver

    def assign_driver(self, colis_id: int, livreur_id: int) -> ColisResponse:
        with transaction(self.repository.session):
            row = self._require(colis_id, lock=True)
            driver = self._require_livreur(livreur_id)
            if driver.id_zone != row.id_zone:
                raise ConflictError("Le livreur ne couvre pas la zone du colis.")
            if row.id_livreur == livreur_id:
                return to_response(row)
            self.repository.update(row, {"id_livreur": livreur_id})
            result = to_response(row)
        logger.info("Affectation colis id=%s livreur=%s", colis_id, livreur_id)
        return result

    def change_status(self, colis_id: int, data: ChangementStatut) -> ColisResponse:
        with transaction(self.repository.session):
            row = self._require(colis_id, lock=True)
            self._require_livreur(data.id_livreur)
            if row.id_livreur != data.id_livreur:
                raise ConflictError("Ce colis n’est pas affecté à ce livreur.")
            if row.statut == data.statut:
                return to_response(row)
            if STATUT_SUIVANT.get(row.statut) != data.statut:
                raise ConflictError("Transition de statut interdite.")
            self.repository.update(row, {"statut": data.statut})
            self.historique.add(
                HistoriqueLivraison(
                    id_colis=row.id, statut=row.statut, commentaire=data.commentaire
                )
            )
            result = to_response(row)
        logger.info(
            "Changement de statut colis id=%s statut=%s", colis_id, data.statut.value
        )
        return result

    def list_page(
        self,
        params: ColisQuery | ColisLivreurQuery,
        *,
        livreur_id: int | None = None,
        client_expediteur_id: int | None = None,
    ) -> Page[ColisResponse]:
        if livreur_id is not None:
            self._require_livreur(livreur_id)
        if (
            client_expediteur_id is not None
            and self.clients.get(client_expediteur_id) is None
        ):
            raise NotFoundError("Client expéditeur introuvable.")
        rows, total = self.repository.list_page(
            params, livreur_id=livreur_id, client_expediteur_id=client_expediteur_id
        )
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
