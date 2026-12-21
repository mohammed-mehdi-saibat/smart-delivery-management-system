import logging
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.db.models import (
    ClientExpediteur,
    Colis,
    Destinataire,
    HistoriqueLivraison,
    Livreur,
    Zone,
)
from app.features.colis.enums import StatutColis
from app.features.historique_livraison.repository import HistoriqueRepository

pytestmark = pytest.mark.skipif(
    os.getenv("SDMS_TEST_POSTGRES") != "1",
    reason="Requires local PostgreSQL with CREATEDB",
)

CONTACT = dict(
    nom="Test", prenom="Test", telephone="01", email="test@example.org", adresse="Test"
)


@pytest.fixture
def payload(client: TestClient) -> dict:
    return {
        "description": "Box",
        "poids": "1.235",
        "ville_destination": "Safi",
        "id_client_expediteur": client.post(
            "/clients-expediteurs", json=CONTACT
        ).json()["id"],
        "id_destinataire": client.post("/destinataires", json=CONTACT).json()["id"],
        "id_zone": client.post(
            "/zones", json={"nom": "Centre", "code_postal": "01"}
        ).json()["id"],
    }


def create(client: TestClient, payload: dict) -> dict:
    response = client.post("/colis", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def driver_id(client: TestClient, zone: int) -> int:
    response = client.post(
        "/livreurs",
        json={
            "nom": "Test",
            "prenom": "Test",
            "telephone": "01",
            "vehicule": "Van",
            "id_zone": zone,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def assign(client: TestClient, row: dict, driver: int) -> dict:
    response = client.patch(f"/colis/{row['id']}/livreur", json={"id_livreur": driver})
    assert response.status_code == 200
    assert response.json() == {**row, "id_livreur": driver}
    return response.json()


def test_assignment_and_reassignment(
    client: TestClient, payload: dict, caplog: pytest.LogCaptureFixture
) -> None:
    row = create(client, payload)
    url = f"/colis/{row['id']}"
    history = client.get(url + "/historique").json()
    first = driver_id(client, payload["id_zone"])
    second = driver_id(client, payload["id_zone"])
    other_zone = client.post(
        "/zones", json={"nom": "Nord", "code_postal": "02"}
    ).json()["id"]
    outside = driver_id(client, other_zone)
    caplog.set_level(logging.INFO, logger="app.features.colis")
    caplog.clear()
    assigned = assign(client, row, first)
    assign(client, assigned, first)
    for driver, code in [(outside, 409), (999, 404), (0, 422)]:
        assert (
            client.patch(url + "/livreur", json={"id_livreur": driver}).status_code
            == code
        )
    assert (
        client.patch(
            url + "/livreur", json={"id_livreur": second, "statut": "livre"}
        ).status_code
        == 422
    )
    assert client.get(url).json() == assigned
    reassigned = assign(client, assigned, second)
    assert client.get(url).json() == reassigned
    assert client.get(url + "/historique").json() == history
    assert client.get(f"/livreurs/{first}/colis").json()["total"] == 0
    assert caplog.messages == [
        f"Affectation colis id={row['id']} livreur={d}" for d in (first, second)
    ]


def test_driver_list_scope_and_order(client: TestClient, payload: dict) -> None:
    driver = driver_id(client, payload["id_zone"])
    other = driver_id(client, payload["id_zone"])
    url = f"/livreurs/{driver}/colis"
    rows = [
        assign(client, create(client, {**payload, "priorite": p}), driver)
        for p in ("basse", "haute", "normale", "haute")
    ]
    assign(client, create(client, payload), other)
    create(client, payload)
    assert client.get(url).json()["items"] == [rows[1], rows[3], rows[2], rows[0]]
    params = {
        "priorite": "haute",
        "id_zone": payload["id_zone"],
        "page": 2,
        "page_size": 1,
    }
    assert client.get(url, params=params).json() == {
        "page": 2,
        "page_size": 1,
        "total": 2,
        "items": [rows[3]],
    }
    assert client.get(url + "?id_zone=999").json()["total"] == 0
    assert client.get(url + "?sort_by=id&order=asc").json()["items"] == rows
    assert client.get(url + "?id_livreur=999").status_code == 422


def test_lifecycle_sender_and_tracking(
    client: TestClient, payload: dict, caplog: pytest.LogCaptureFixture
) -> None:
    driver = driver_id(client, payload["id_zone"])
    row = assign(client, create(client, payload), driver)
    url = f"/colis/{row['id']}"
    pending = create(client, payload)
    other = client.post("/clients-expediteurs", json=CONTACT).json()["id"]
    create(client, {**payload, "id_client_expediteur": other})
    caplog.set_level(logging.INFO, logger="app.features.colis")
    caplog.clear()
    steps = ["collecte", "en_stock", "en_transit", "livre"]
    for i, status in enumerate(steps):
        data = {"statut": status, "id_livreur": driver}
        if i == 0:
            data["commentaire"] = "Internal note"
        for body in (data, {**data, "commentaire": "Ignored retry"}):
            response = client.patch(url + "/statut", json=body)
            assert response.status_code == 200
            assert response.json() == {**row, "statut": status}
        assert client.get(url + "/suivi").json() == {
            "id": row["id"],
            "statut": status,
            "date_creation": row["date_creation"],
        }
    history = client.get(url + "/historique").json()["items"]
    assert [item["statut"] for item in history] == ["cree", *steps]
    assert [item["commentaire"] for item in history] == [
        None,
        "Internal note",
        None,
        None,
        None,
    ]
    assert caplog.messages == [
        f"Changement de statut colis id={row['id']} statut={s}" for s in steps
    ]
    sender = f"/clients-expediteurs/{payload['id_client_expediteur']}/colis"
    delivered = {**row, "statut": "livre"}
    assert client.get(sender).json()["items"] == [delivered, pending]
    assert client.get(sender + "?statut=livre&ville_destination=Safi").json()[
        "items"
    ] == [delivered]
    assert client.get(sender + "?order=desc&page_size=1").json() == {
        "page": 1,
        "page_size": 1,
        "total": 2,
        "items": [pending],
    }
    assert client.get(sender + "?id_client_expediteur=999").status_code == 422


def test_invalid_delivery_operations(client: TestClient, payload: dict) -> None:
    row = create(client, payload)
    driver = driver_id(client, payload["id_zone"])
    other = driver_id(client, payload["id_zone"])
    url = f"/colis/{row['id']}"
    data = {"id_livreur": driver, "statut": "collecte"}
    for missing in [
        "/livreurs/999/colis",
        "/clients-expediteurs/999/colis",
        "/colis/999/suivi",
    ]:
        assert client.get(missing).status_code == 404
    assert (
        client.patch("/colis/999/livreur", json={"id_livreur": driver}).status_code
        == 404
    )
    assert client.patch("/colis/999/statut", json=data).status_code == 404
    assert client.patch(url + "/statut", json=data).status_code == 409
    assert client.get(url).json() == row
    assigned = assign(client, row, driver)
    for change, code in [
        ({"id_livreur": 999}, 404),
        ({"id_livreur": other}, 409),
        ({"id_livreur": other, "statut": "cree"}, 409),
        ({"statut": "en_stock"}, 409),
        ({"statut": "bad"}, 422),
        ({"priorite": "basse"}, 422),
    ]:
        assert (
            client.patch(url + "/statut", json={**data, **change}).status_code == code
        )
    assert client.get(url).json() == assigned
    assert client.get(url + "/historique").json()["total"] == 1
    assert client.patch(url + "/statut", json=data).status_code == 200
    assert (
        client.patch(url + "/statut", json={**data, "statut": "cree"}).status_code
        == 409
    )
    assert client.get(url).json() == {**assigned, "statut": "collecte"}
    assert client.get(url + "/historique").json()["total"] == 2


def test_concurrent_retries_create_one_event(client: TestClient, payload: dict) -> None:
    driver = driver_id(client, payload["id_zone"])
    row = assign(client, create(client, payload), driver)
    url = f"/colis/{row['id']}"
    start = Barrier(2, timeout=10)

    def collect() -> int:
        start.wait()
        return client.patch(
            url + "/statut", json={"id_livreur": driver, "statut": "collecte"}
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        requests = [workers.submit(collect) for _ in range(2)]
        assert [request.result() for request in requests] == [200, 200]
    events = client.get(url + "/historique").json()["items"]
    assert [event["statut"] for event in events] == ["cree", "collecte"]


def test_status_rolls_back_with_failed_history(
    client: TestClient,
    payload: dict,
    api_database: Engine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    driver = driver_id(client, payload["id_zone"])
    row = assign(client, create(client, payload), driver)
    url = f"/colis/{row['id']}"
    before = client.get(url + "/historique").json()
    original_add = HistoriqueRepository.add

    def fail_insert(repo: HistoriqueRepository, event: HistoriqueLivraison) -> None:
        assert (
            repo.session.scalar(select(Colis.statut).where(Colis.id == row["id"]))
            == StatutColis.COLLECTE
        )
        event.id_colis = -1
        original_add(repo, event)

    monkeypatch.setattr(HistoriqueRepository, "add", fail_insert)
    caplog.set_level(logging.INFO, logger="app.features.colis")
    caplog.clear()
    response = client.patch(
        url + "/statut", json={"id_livreur": driver, "statut": "collecte"}
    )
    assert response.status_code == 409
    assert not caplog.messages
    with Session(api_database) as session:
        assert session.get(Colis, row["id"]).statut == StatutColis.CREE
    assert client.get(url).json() == row
    assert client.get(url + "/historique").json() == before


def test_create_defaults_and_storage(
    client: TestClient, payload: dict, api_database: Engine
) -> None:
    row = create(client, payload)
    assert row["id"] > 0
    assert datetime.fromisoformat(row["date_creation"]).utcoffset() == timedelta(0)
    assert row == {
        **payload,
        "id": row["id"],
        "date_creation": row["date_creation"],
        "id_livreur": None,
        "statut": "cree",
        "priorite": "normale",
    }
    with Session(api_database) as session:
        parcel = session.get(Colis, row["id"])
        assert parcel.poids == Decimal("1.235")
        assert parcel.statut is StatutColis.CREE
        assert parcel.date_creation == datetime.fromisoformat(row["date_creation"])
        event = session.scalars(select(HistoriqueLivraison)).one()
        assert event.id_colis == parcel.id and event.statut == parcel.statut
        assert (
            event.commentaire is None and event.date_changement == parcel.date_creation
        )
    assert create(client, {**payload, "poids": 0.001})["poids"] == "0.001"
    assert create(client, {**payload, "poids": "9999999.999"})["poids"] == "9999999.999"
    with Session(api_database) as session:
        assert [len(p.historique) for p in session.scalars(select(Colis))] == [1, 1, 1]


def test_retrieve_parcels(client: TestClient, payload: dict) -> None:
    row = create(client, payload)
    assert client.get("/colis").json() == {
        "items": [row],
        "total": 1,
        "page": 1,
        "page_size": 20,
    }
    assert client.get(f"/colis/{row['id']}").json() == row
    assert client.get("/colis/abc").status_code == 422
    assert client.get("/colis/0").status_code == 422


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE"])
def test_missing_parcel(client: TestClient, payload: dict, method: str) -> None:
    body = {**payload, "priorite": "haute"} if method in ("PUT", "PATCH") else None
    response = client.request(method, "/colis/999", json=body)
    assert response.status_code == 404
    assert response.json() == {"detail": "Colis introuvable."}
    assert client.get("/colis").json()["total"] == 0


def test_parcel_keyword_fields_and_literals(client: TestClient, payload: dict) -> None:
    sender = client.post(
        "/clients-expediteurs", json={**CONTACT, "nom": "Rami", "prenom": "Meryem"}
    ).json()
    recipient = client.post(
        "/destinataires", json={**CONTACT, "nom": "Naciri", "prenom": "Omar"}
    ).json()
    row = create(
        client,
        {
            **payload,
            "description": "Dossier 50%_A/B",
            "ville_destination": "Tanger",
            "id_client_expediteur": sender["id"],
            "id_destinataire": recipient["id"],
        },
    )
    create(client, payload)
    assert (
        client.get("/colis", params={"q": "Rami", "ville_destination": "Safi"}).json()[
            "total"
        ]
        == 0
    )
    assert (
        client.get(
            "/colis", params={"q": "Rami", "ville_destination": "Tanger"}
        ).json()["total"]
        == 1
    )
    for term in [
        str(row["id"]),
        "oSSi",
        "ANGer",
        "RAMI",
        "mery",
        "naci",
        "OMAR",
        "%",
        "_",
        "A/B",
    ]:
        result = client.get("/colis", params={"q": term})
        assert result.json() == {
            "items": [row],
            "page": 1,
            "page_size": 20,
            "total": 1,
        }, term
    for term in ["' OR 1=1 --", "%x_", "9999999999999999999999999999", "absent"]:
        assert client.get("/colis", params={"q": term}).json() == {
            "items": [],
            "page": 1,
            "page_size": 20,
            "total": 0,
        }


def test_search_scopes_order_and_pages(client: TestClient, payload: dict) -> None:
    driver = driver_id(client, payload["id_zone"])
    second_driver = driver_id(client, payload["id_zone"])
    other_sender = client.post("/clients-expediteurs", json=CONTACT).json()["id"]
    same = {**payload, "description": "Test", "priorite": "haute"}
    first = assign(client, create(client, same), driver)
    second = assign(client, create(client, same), driver)
    normal = assign(client, create(client, payload), driver)
    low = assign(client, create(client, {**payload, "priorite": "basse"}), driver)
    outside = assign(
        client,
        create(client, {**same, "id_client_expediteur": other_sender}),
        second_driver,
    )
    filters = {
        "q": "tEsT",
        "statut": "cree",
        "priorite": "haute",
        "ville_destination": "Safi",
        "id_zone": payload["id_zone"],
    }
    assert client.get("/colis", params=filters).json()["items"] == [
        first,
        second,
        outside,
    ]
    sender_url = f"/clients-expediteurs/{payload['id_client_expediteur']}/colis"
    driver_url = f"/livreurs/{driver}/colis"
    for url, params in [
        (sender_url, filters),
        (driver_url, {"q": "Test", "priorite": "haute", "id_zone": payload["id_zone"]}),
    ]:
        for page, items in [(1, [first]), (2, [second]), (3, [])]:
            response = client.get(url, params={**params, "page": page, "page_size": 1})
            assert response.json() == {
                "items": items,
                "page": page,
                "page_size": 1,
                "total": 2,
            }
        assert client.get(url, params={"q": outside["id"]}).json()["total"] == 0
    assert client.get(driver_url, params={"q": "test"}).json()["items"] == [
        first,
        second,
        normal,
        low,
    ]
    for order, expected in [
        ("asc", [low, normal, first, second]),
        ("desc", [first, second, normal, low]),
    ]:
        response = client.get(
            sender_url, params={"q": "test", "sort_by": "priorite", "order": order}
        )
        assert response.json()["items"] == expected


def test_individual_filters_and_search_validation(
    client: TestClient, payload: dict
) -> None:
    assert client.get("/colis?q=test").json()["total"] == 0
    driver = driver_id(client, payload["id_zone"])
    row = assign(client, create(client, {**payload, "priorite": "haute"}), driver)
    response = client.patch(
        f"/colis/{row['id']}/statut", json={"id_livreur": driver, "statut": "collecte"}
    )
    assert response.status_code == 200
    zone = client.post("/zones", json={"nom": "Sud", "code_postal": "02"}).json()["id"]
    create(client, {**payload, "id_zone": zone, "ville_destination": "Rabat"})
    for field in ["statut", "priorite", "ville_destination", "id_zone"]:
        params = {field: response.json()[field], "page_size": 100}
        assert client.get("/colis", params=params).json()["items"] == [response.json()]
    for invalid in [
        {"q": "  "},
        {"statut": "other"},
        {"priorite": "other"},
        {"id_zone": 0},
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"order": "sideways"},
        {"sort_by": "id DESC"},
    ]:
        assert client.get("/colis", params={"q": "test", **invalid}).status_code == 422


def test_combined_filters(client: TestClient, payload: dict) -> None:
    first = create(client, {**payload, "priorite": "haute"})
    second = create(client, {**payload, "priorite": "haute"})
    third = create(client, {**payload, "poids": "4.200", "ville_destination": "Rabat"})
    params = {
        "statut": "cree",
        "priorite": "haute",
        "ville_destination": "Safi",
        "id_zone": payload["id_zone"],
    }
    assert client.get("/colis", params=params).json()["items"] == [first, second]
    for field, value in [
        ("statut", "livre"),
        ("priorite", "basse"),
        ("ville_destination", "Rabat"),
        ("id_zone", 999),
    ]:
        assert (
            client.get("/colis", params={**params, field: value}).json()["items"] == []
        )
    query = {"page_size": 1, "sort_by": "poids", "order": "desc"}
    for i, row in enumerate([third, first, second], 1):
        assert client.get("/colis", params={**query, "page": i}).json() == {
            "items": [row],
            "page": i,
            "page_size": 1,
            "total": 3,
        }
    assert client.get("/colis?sort_by=__dict__").status_code == 422
    assert client.get("/colis?page_size=101").status_code == 422


def test_replace_and_patch(
    client: TestClient, payload: dict, api_database: Engine
) -> None:
    row = create(client, payload)
    url = f"/colis/{row['id']}"
    history = client.get(url + "/historique").json()
    replacement = {
        **payload,
        "priorite": "haute",
        "poids": 2.5,
        "description": "Books",
        "ville_destination": "Fes",
    }
    response = client.put(url, json=replacement)
    expected = {**row, **replacement, "poids": "2.500"}
    assert response.status_code == 200 and response.json() == expected
    for field in replacement:
        incomplete = replacement.copy()
        incomplete.pop(field)
        assert client.put(url, json=incomplete).status_code == 422
    for changes in [{}, {"poids": 4}, {"priorite": "basse"}]:
        response = client.patch(url, json=changes)
        expected.update(changes)
        if "poids" in changes:
            expected["poids"] = "4.000"
        assert response.status_code == 200 and response.json() == expected
        assert client.get(url).json() == expected
    assert client.get(url + "/historique").json() == history
    with Session(api_database) as session:
        assert session.get(Colis, row["id"]).poids == Decimal("4")


def test_validate_associations_and_protected_fields(
    client: TestClient, payload: dict
) -> None:
    row = create(client, payload)
    url = f"/colis/{row['id']}"
    for field in ["id_client_expediteur", "id_destinataire", "id_zone"]:
        missing = payload.copy()
        missing.pop(field)
        assert client.post("/colis", json=missing).status_code == 422
        for method in ["POST", "PUT", "PATCH"]:
            invalid = {**payload, "priorite": "haute", field: 999}
            response = client.request(
                method, "/colis" if method == "POST" else url, json=invalid
            )
            assert response.status_code == 404
    for field, value in {
        "id": 23,
        "statut": "livre",
        "date_creation": row["date_creation"],
        "id_livreur": 2,
        "poids": "1.0001",
    }.items():
        assert (
            client.patch(url, json={"description": "Changed", field: value}).status_code
            == 422
        )
    assert client.get("/colis").json()["items"] == [row]
    assert client.get(url + "/historique").json()["total"] == 1


def test_correct_contacts_and_log_operations(
    client: TestClient, payload: dict, caplog: pytest.LogCaptureFixture
) -> None:
    changes = {
        "id_client_expediteur": client.post(
            "/clients-expediteurs", json=CONTACT
        ).json()["id"],
        "id_destinataire": client.post("/destinataires", json=CONTACT).json()["id"],
    }
    caplog.set_level(logging.INFO, logger="app.features.colis")
    row = create(client, payload)
    url = f"/colis/{row['id']}"
    assert client.patch(url, json=changes).status_code == 200
    assert client.get(url).json() == {**row, **changes}
    assert client.get(url + "/historique").json()["total"] == 1
    assert client.delete(url).status_code == 204
    assert [
        r.message for r in caplog.records if r.name == "app.features.colis.service"
    ] == [
        f"{action} colis id={row['id']}"
        for action in ("Création", "Correction", "Suppression")
    ]


def test_zone_conflict_and_delete(
    client: TestClient, payload: dict, api_database: Engine
) -> None:
    row = create(client, payload)
    url = f"/colis/{row['id']}"
    new_zone = client.post("/zones", json={"nom": "Nord", "code_postal": "02"}).json()[
        "id"
    ]
    assert client.patch(url, json={"id_zone": new_zone}).json()["id_zone"] == new_zone
    with Session(api_database) as session, session.begin():
        parcel = session.get(Colis, row["id"])
        driver = Livreur(
            nom="Test", prenom="Test", telephone="01", vehicule="Van", id_zone=new_zone
        )
        parcel.livreur = driver
        session.flush()
        driver_id = driver.id
    for method in ["PUT", "PATCH"]:
        response = client.request(method, url, json={**payload, "priorite": "haute"})
        assert response.status_code == 409
        assert client.get(url).json() == {
            **row,
            "id_zone": new_zone,
            "id_livreur": driver_id,
        }
    assert client.get(url + "/historique").json()["total"] == 1
    response = client.delete(url)
    assert response.status_code == 204 and not response.content
    assert client.get(url + "/historique").status_code == 404
    assert client.delete(url).status_code == 404
    with Session(api_database) as session:
        assert session.get(Colis, row["id"]) is None
        assert session.scalar(select(HistoriqueLivraison)) is None
        assert session.get(ClientExpediteur, row["id_client_expediteur"])
        assert session.get(Destinataire, row["id_destinataire"])
        assert session.get(Livreur, driver_id).id_zone == new_zone
        assert session.get(Zone, new_zone) and session.get(Zone, row["id_zone"])


def test_history_order_and_scope(
    client: TestClient, payload: dict, api_database: Engine
) -> None:
    row = create(client, payload)
    create(client, payload)
    url = f"/colis/{row['id']}/historique"
    first = client.get(url).json()["items"][0]
    assert first == {
        "id": first["id"],
        "id_colis": row["id"],
        "statut": "cree",
        "date_changement": row["date_creation"],
        "commentaire": None,
    }
    stamp = datetime.fromisoformat(first["date_changement"])
    with Session(api_database) as session, session.begin():
        for minutes in (2, 1, 1):
            session.add(
                HistoriqueLivraison(
                    id_colis=row["id"],
                    statut=StatutColis.CREE,
                    date_changement=stamp + timedelta(minutes=minutes),
                )
            )
    entries = client.get(url).json()
    assert entries["total"] == 4
    assert entries["items"] == sorted(
        entries["items"], key=lambda item: (item["date_changement"], item["id"])
    )
    assert (
        client.get(url + "?page=2&page_size=2").json()["items"] == entries["items"][2:]
    )
    for method in ["POST", "PUT", "PATCH", "DELETE"]:
        assert client.request(method, url).status_code == 405


def test_history_failure_rolls_back_creation(
    client: TestClient,
    payload: dict,
    api_database: Engine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    original_add = HistoriqueRepository.add

    def fail_insert(repo: HistoriqueRepository, event: HistoriqueLivraison) -> None:
        assert event.id_colis > 0
        assert repo.session.get(Colis, event.id_colis) is not None
        event.id_colis = -1
        original_add(repo, event)

    monkeypatch.setattr(HistoriqueRepository, "add", fail_insert)
    caplog.set_level(logging.INFO, logger="app.features.colis")
    response = client.post("/colis", json=payload)
    assert response.status_code == 409
    assert "INSERT" not in response.text
    assert not any(
        record.name == "app.features.colis.service" for record in caplog.records
    )
    with Session(api_database) as session:
        assert session.scalar(select(Colis)) is None
        assert session.scalar(select(HistoriqueLivraison)) is None
