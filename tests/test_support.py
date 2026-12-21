import logging
import os
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.db.models import ClientExpediteur, Colis, Destinataire, Livreur, Zone
from app.db.transaction import transaction
from app.features.colis.enums import PrioriteColis, StatutColis

pytestmark = pytest.mark.skipif(
    os.getenv("SDMS_TEST_POSTGRES") != "1",
    reason="Requires local PostgreSQL with CREATEDB",
)

ZONE = {"nom": "Centre", "code_postal": "00123"}
CONTACT = {
    "nom": "Amrani",
    "prenom": "Sara",
    "email": "sara@example.org",
    "telephone": "0612345678",
    "adresse": "Rue de test",
}
DRIVER = {
    "nom": "Alaoui",
    "prenom": "Omar",
    "telephone": "0600123456",
    "vehicule": "Fourgon",
}
SENDER = "/clients-expediteurs"
RECIPIENT = "/destinataires"


def create(client: TestClient, path: str, payload: dict) -> dict:
    response = client.post(path, json=payload)
    assert response.status_code == 201, response.text
    row = response.json()
    assert row["id"] > 0 and row == {**payload, "id": row["id"]}
    return row


@pytest.mark.parametrize(
    "path,model", [(SENDER, ClientExpediteur), (RECIPIENT, Destinataire)]
)
def test_contact_lifecycle(
    client: TestClient,
    api_database: Engine,
    path: str,
    model: type,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="app")
    row = create(client, path, CONTACT)
    identifiant = row["id"]
    url = f"{path}/{identifiant}"
    assert client.get(url).json() == row
    assert client.get(path).json() == {
        "items": [row],
        "page": 1,
        "page_size": 20,
        "total": 1,
    }
    with Session(api_database) as session:
        assert session.get(model, identifiant).telephone == CONTACT["telephone"]
    for invalid in [
        {"id": 5},
        {"prenom": None},
        {"email": "bad"},
        {"adresse": "  "},
        {"extra": "test"},
    ]:
        assert client.patch(url, json={"nom": "Change", **invalid}).status_code == 422
    assert client.get(url).json() == row
    correction = {"adresse": "Nouvelle adresse", "telephone": "0012"}
    response = client.patch(url, json=correction)
    assert response.status_code == 200 and response.json() == {**row, **correction}
    with Session(api_database) as session:
        assert session.get(model, identifiant).telephone == "0012"
    response = client.delete(url)
    assert response.status_code == 204 and not response.content
    with Session(api_database) as session:
        assert session.get(model, identifiant) is None
    assert client.get(url).status_code == 404
    assert client.patch(url, json=correction).status_code == 404
    assert client.delete(url).status_code == 404
    messages = [r.message for r in caplog.records if r.name.startswith("app.features.")]
    assert len(messages) == 3 and all(f"id={identifiant}" in m for m in messages)
    assert all(value not in " ".join(messages) for value in CONTACT.values())


def test_zones_and_drivers(client: TestClient, api_database: Engine) -> None:
    first = create(client, "/zones", ZONE)
    second = create(client, "/zones", {**ZONE, "nom": "Nord"})
    assert client.get(f"/zones/{first['id']}").json() == first
    assert client.get("/zones?sort_by=nom&order=desc").json()["items"] == [
        second,
        first,
    ]
    assert client.post("/livreurs", json={**DRIVER, "id_zone": 999}).status_code == 404
    assert client.get("/livreurs").json()["total"] == 0
    driver = create(client, "/livreurs", {**DRIVER, "id_zone": first["id"]})
    create(client, "/livreurs", {**DRIVER, "id_zone": second["id"]})
    assert client.get(f"/livreurs/{driver['id']}").json() == driver
    params = {"q": "FoUR", "id_zone": first["id"], "sort_by": "prenom"}
    result = client.get("/livreurs", params=params).json()
    assert result["items"] == [driver] and result["total"] == 1
    assert client.get("/livreurs?q=absent").json()["total"] == 0
    with Session(api_database) as session:
        assert session.get(Livreur, driver["id"]).zone.code_postal == "00123"
    for path in ["/zones/999", "/livreurs/999"]:
        assert client.get(path).status_code == 404
        assert client.delete(path).status_code == 405


def test_contact_and_driver_search_fields(client: TestClient) -> None:
    sender = create(client, SENDER, {**CONTACT, "adresse": "Rue des Oliviers %_"})
    create(
        client,
        SENDER,
        {
            **CONTACT,
            "nom": "Autre",
            "prenom": "Test",
            "telephone": "0900",
            "email": "test@example.net",
        },
    )
    zone = create(client, "/zones", {"nom": "Plateau Nord", "code_postal": "00430"})
    other_zone = create(client, "/zones", ZONE)
    driver = create(client, "/livreurs", {**DRIVER, "id_zone": zone["id"]})
    create(
        client,
        "/livreurs",
        {
            "nom": "Test",
            "prenom": "Test",
            "telephone": "0999",
            "vehicule": "Auto",
            "id_zone": other_zone["id"],
        },
    )
    for path, expected, terms in [
        (
            SENDER,
            sender,
            ["AMRA", "sArA", "06123", "@example.org", "OLIVIERS", "%", "_"],
        ),
        ("/livreurs", driver, ["ALAOUI", "oMaR", "06001", "FOUR", "pLaTEau", "00430"]),
    ]:
        for term in terms:
            page = client.get(path, params={"q": term}).json()
            assert page["items"] == [expected] and page["total"] == 1, term
    assert (
        client.get(
            "/livreurs", params={"q": "Nord", "id_zone": other_zone["id"]}
        ).json()["total"]
        == 0
    )


def test_sender_search_and_pagination(client: TestClient) -> None:
    rows = [
        create(client, SENDER, {**CONTACT, "nom": name})
        for name in ["Ben", "Zaki", "Ben", "Ali"]
    ]
    params = {"sort_by": "nom", "order": "desc", "page_size": 2}
    first = client.get(SENDER, params=params).json()
    second = client.get(SENDER, params={**params, "page": 2}).json()
    assert first == {"items": [rows[1], rows[0]], "page": 1, "page_size": 2, "total": 4}
    assert second == {
        "items": [rows[2], rows[3]],
        "page": 2,
        "page_size": 2,
        "total": 4,
    }
    assert client.get(SENDER, params={"q": "bEn"}).json()["items"] == [rows[0], rows[2]]
    assert client.get(SENDER, params={"q": "%"}).json()["total"] == 0
    assert client.get(SENDER, params={"page": 9, "page_size": 1}).json()["items"] == []


def test_invalid_requests(client: TestClient) -> None:
    for path, payload in [
        ("/zones", {**ZONE, "nom": " "}),
        ("/zones", {**ZONE, "code_postal": 123}),
        (SENDER, {**CONTACT, "email": "invalid"}),
        (RECIPIENT, {**CONTACT, "id": 4}),
        (RECIPIENT, {**CONTACT, "telephone": 123}),
        ("/livreurs", {**DRIVER, "id_zone": 0}),
        ("/livreurs", {**DRIVER, "id_zone": True}),
        ("/livreurs", {**DRIVER, "id_zone": 1, "other": 1}),
    ]:
        assert client.post(path, json=payload).status_code == 422
    for path in [SENDER, RECIPIENT, "/zones", "/livreurs"]:
        assert client.get(path).json()["total"] == 0
        for params in [
            {"page": 0},
            {"page_size": 101},
            {"order": "unknown"},
            {"sort_by": "__dict__"},
        ]:
            assert client.get(path, params=params).status_code == 422
    assert client.get("/livreurs?id_zone=-1").status_code == 422


def test_transaction_rolls_back_earlier_write(api_database: Engine) -> None:
    with Session(api_database) as session:
        with pytest.raises(ConflictError):
            with transaction(session):
                session.add(Zone(**ZONE))
                session.flush()
                session.add(Livreur(**DRIVER, id_zone=999))
        assert not session.in_transaction()
        assert session.scalar(select(Zone)) is None
    with Session(api_database) as independent:
        assert independent.scalar(select(Zone)) is None
        assert independent.scalar(select(Livreur)) is None


def test_referenced_contacts_cannot_be_deleted(
    client: TestClient, api_database: Engine
) -> None:
    sender = create(client, SENDER, CONTACT)
    recipient = create(client, RECIPIENT, CONTACT)
    zone = create(client, "/zones", ZONE)
    driver = create(client, "/livreurs", {**DRIVER, "id_zone": zone["id"]})
    with Session(api_database) as session, session.begin():
        session.add(
            Colis(
                description="Test",
                poids=Decimal("1"),
                statut=StatutColis.CREE,
                priorite=PrioriteColis.NORMALE,
                ville_destination="Safi",
                id_client_expediteur=sender["id"],
                id_destinataire=recipient["id"],
                id_zone=zone["id"],
                id_livreur=driver["id"],
            )
        )
    for path, row in [(SENDER, sender), (RECIPIENT, recipient)]:
        url = f"{path}/{row['id']}"
        response = client.delete(url)
        assert response.status_code == 409
        assert response.json() == {
            "detail": "Opération incompatible avec les données existantes."
        }
        assert client.get(url).json() == row
    with Session(api_database) as session:
        parcel = session.scalars(select(Colis)).one()
        assert parcel.id_livreur == driver["id"]
        assert parcel.id_client_expediteur == sender["id"]
        assert parcel.id_destinataire == recipient["id"]
