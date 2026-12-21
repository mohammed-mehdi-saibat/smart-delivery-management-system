import os
from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, delete, inspect, text, update
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    ClientExpediteur,
    Colis,
    Destinataire,
    HistoriqueLivraison,
    Livreur,
    Zone,
)
from app.db.session import build_engine, get_engine
from app.features.colis.enums import PrioriteColis, StatutColis

pytestmark = pytest.mark.skipif(
    os.getenv("SDMS_TEST_POSTGRES") != "1",
    reason="Requires local PostgreSQL with CREATEDB",
)

FIELDS = {
    "clients_expediteurs": "id nom prenom email telephone adresse",
    "destinataires": "id nom prenom email telephone adresse",
    "zones": "id nom code_postal",
    "livreurs": "id nom prenom telephone vehicule id_zone",
    "colis": "id description poids statut priorite ville_destination id_livreur "
    "id_client_expediteur id_destinataire id_zone date_creation",
    "historique_livraison": "id id_colis statut date_changement commentaire",
}


@pytest.fixture(scope="module")
def database() -> Iterator[Engine]:
    admin = get_engine()
    name = f"sdms_test_{uuid4().hex}"
    engine = build_engine(admin.url.set(database=name))
    with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.exec_driver_sql(f'CREATE DATABASE "{name}"')
        try:
            with engine.connect() as target:
                assert target.scalar(text("SELECT current_database()")) == name
                target.rollback()
                config = Config("alembic.ini")
                config.attributes["connection"] = target
                command.upgrade(config, "head")
            yield engine
        finally:
            engine.dispose()
            conn.exec_driver_sql(f'DROP DATABASE "{name}"')


def test_migration_cycle(database: Engine) -> None:
    with database.connect() as conn:
        name = conn.scalar(text("SELECT current_database()"))
        assert name == database.url.database and name.startswith("sdms_test_")
        conn.rollback()
        config = Config("alembic.ini")
        config.attributes["connection"] = conn
        command.current(config, verbose=True)
        command.check(config)
        command.downgrade(config, "base")
        assert set(inspect(conn).get_table_names()) == {"alembic_version"}
        assert inspect(conn).get_enums() == []
        conn.rollback()
        command.upgrade(config, "head")
        command.current(config, verbose=True)
        command.check(config)
        assert set(inspect(conn).get_table_names()) == set(FIELDS) | {"alembic_version"}
        assert {e["name"] for e in inspect(conn).get_enums()} == {
            "statut_colis",
            "priorite_colis",
        }


def test_schema(database: Engine) -> None:
    schema = inspect(database)
    assert set(schema.get_table_names()) == set(FIELDS) | {"alembic_version"}
    for table, fields in FIELDS.items():
        columns = {c["name"]: c for c in schema.get_columns(table)}
        assert set(columns) == set(fields.split())
        assert schema.get_pk_constraint(table)["constrained_columns"] == ["id"]
        assert "identity" in columns["id"]
        for field, column in columns.items():
            assert column["nullable"] == (field in {"id_livreur", "commentaire"})
    weight = next(
        c["type"] for c in schema.get_columns("colis") if c["name"] == "poids"
    )
    assert (weight.precision, weight.scale) == (10, 3)
    assert {e["name"]: e["labels"] for e in schema.get_enums()} == {
        "statut_colis": [member.value for member in StatutColis],
        "priorite_colis": [member.value for member in PrioriteColis],
    }


@pytest.fixture
def session(database: Engine) -> Iterator[Session]:
    with Session(database) as session:
        yield session


@pytest.fixture
def parcel(session: Session) -> Colis:
    contact = dict(
        nom="Test",
        prenom="Test",
        email="test@example.org",
        telephone="01",
        adresse="Test",
    )
    parcel = Colis(
        description="Box",
        poids=Decimal("1.235"),
        statut=StatutColis.CREE,
        priorite=PrioriteColis.NORMALE,
        ville_destination="Safi",
        zone=Zone(nom="Safi", code_postal="00001"),
        client_expediteur=ClientExpediteur(**contact),
        destinataire=Destinataire(**contact),
        historique=[HistoriqueLivraison(statut=StatutColis.CREE)],
    )
    session.add(parcel)
    session.flush()
    session.expire_all()
    return parcel


def assign_driver(session: Session, parcel: Colis) -> Livreur:
    driver = Livreur(
        nom="Test", prenom="Test", telephone="01", vehicule="Van", zone=parcel.zone
    )
    parcel.livreur = driver
    session.flush()
    return driver


def test_driver_restricts_zone_deletion(session: Session, parcel: Colis) -> None:
    driver = assign_driver(session, parcel)
    zone = driver.zone
    session.delete(parcel)
    session.flush()
    session.delete(zone)
    with pytest.raises(IntegrityError) as error:
        session.flush()
    assert error.value.orig.sqlstate == "23503"


def test_relationships_and_defaults(session: Session, parcel: Colis) -> None:
    assert parcel.livreur is None and parcel.id_livreur is None
    assert parcel.poids == Decimal("1.235")
    assert parcel.client_expediteur.colis == parcel.destinataire.colis == [parcel]
    assert parcel.zone.colis == [parcel]
    history = parcel.historique[0]
    assert history.colis is parcel and history.statut is StatutColis.CREE
    for stamp in (history.date_changement, parcel.date_creation):
        assert stamp.utcoffset() == timedelta(0)
    driver = assign_driver(session, parcel)
    session.expire_all()
    assert parcel.livreur is driver and driver.colis == [parcel]
    assert parcel.zone.livreurs == [driver]
    assert all(
        row.id > 0
        for row in (
            parcel,
            driver,
            parcel.zone,
            history,
            parcel.client_expediteur,
            parcel.destinataire,
        )
    )


def test_enum_round_trip(session: Session, parcel: Colis) -> None:
    for status in StatutColis:
        parcel.statut = status
        session.flush()
        session.refresh(parcel)
        assert parcel.statut is status
    for priority in PrioriteColis:
        parcel.priorite = priority
        session.flush()
        session.refresh(parcel)
        assert parcel.priorite is priority


@pytest.mark.parametrize("field,value", [("statut", "CREE"), ("priorite", "unknown")])
def test_invalid_enum(session: Session, parcel: Colis, field: str, value: str) -> None:
    with pytest.raises(DataError) as error:
        session.execute(update(Colis).values({field: value}))
    assert error.value.orig.sqlstate == "22P02"


@pytest.mark.parametrize(
    "weight", ["0", "-1", "NaN", "Infinity", "-Infinity", "10000000"]
)
def test_invalid_weight(session: Session, parcel: Colis, weight: str) -> None:
    with pytest.raises((IntegrityError, DataError)) as error:
        session.execute(update(Colis).values(poids=Decimal(weight)))
    assert error.value.orig.sqlstate in {"23514", "22003"}


@pytest.mark.parametrize(
    "model,field",
    [
        (Colis, "id_livreur"),
        (Colis, "id_zone"),
        (Colis, "id_destinataire"),
        (Colis, "id_client_expediteur"),
        (HistoriqueLivraison, "id_colis"),
        (Livreur, "id_zone"),
    ],
)
def test_invalid_reference(
    session: Session, parcel: Colis, model: type, field: str
) -> None:
    if model is Livreur:
        assign_driver(session, parcel)
    with pytest.raises(IntegrityError) as error:
        session.execute(update(model).values({field: -1}))
    assert error.value.orig.sqlstate == "23503"


@pytest.mark.parametrize(
    "parent", ["client_expediteur", "destinataire", "zone", "livreur"]
)
def test_restricted_deletion(session: Session, parcel: Colis, parent: str) -> None:
    if parent == "livreur":
        assign_driver(session, parcel)
    record = getattr(parcel, parent)
    assert parcel in record.colis
    session.delete(record)
    with pytest.raises(IntegrityError) as error:
        session.flush()
    assert error.value.orig.sqlstate == "23503"


def test_history_cascade(session: Session, parcel: Colis) -> None:
    history_id = parcel.historique[0].id
    session.execute(delete(Colis).where(Colis.id == parcel.id))
    session.expire_all()
    assert session.get(HistoriqueLivraison, history_id) is None
