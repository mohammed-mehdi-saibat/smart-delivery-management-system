from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.main import app

PARCEL = {
    "description": "Box",
    "poids": 1.5,
    "ville_destination": "Fes",
    "id_zone": 1,
    "id_client_expediteur": 1,
    "id_destinataire": 1,
}
REPLACEMENT = {**PARCEL, "priorite": "basse"}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    session = MagicMock(spec=Session)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    with TestClient(app) as test_client:
        yield test_client
    assert not session.mock_calls


def test_root_and_health(client: TestClient) -> None:
    for path, expected in [
        ("/", {"message": "Welcome To SDMS"}),
        ("/health", {"status": "Healthy"}),
    ]:
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == expected


@pytest.mark.parametrize("field", ["statut", "priorite"])
def test_invalid_filter(client: TestClient, field: str) -> None:
    assert client.get("/colis", params={field: "unknown"}).status_code == 422


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
@pytest.mark.parametrize(
    "invalid",
    [
        {"poids": 0},
        {"poids": -1},
        {"poids": "Infinity"},
        {"poids": "-Infinity"},
        {"poids": "NaN"},
        {"description": ""},
        {"description": "  \t"},
        {"ville_destination": "  "},
        {"priorite": "unknown"},
        {"prioritee": "basse"},
        {"id": 88},
        {"id_livreur": None},
        {"date_creation": "2024-01-01T00:00:00Z"},
        {"poids": "0.0001"},
        {"poids": "10000000"},
        {"poids": "1.2345"},
        {"id_zone": 0},
        {"id_client_expediteur": -1},
        {"id_destinataire": True},
        {"statut": "livre"},
        *({field: None} for field in REPLACEMENT),
    ],
)
def test_invalid_write_rejected_before_database_access(
    client: TestClient, method: str, invalid: dict
) -> None:
    path = "/colis" if method == "POST" else "/colis/1"
    response = client.request(method, path, json={**REPLACEMENT, **invalid})
    assert response.status_code == 422


def test_put_requires_priority(client: TestClient) -> None:
    assert client.put("/colis/1", json=PARCEL).status_code == 422


@pytest.mark.parametrize(
    "weight",
    [
        "1e999",
        "Infinity",
        "-Infinity",
        "NaN",
        "1.00000000000000001",
        "9999999.99900000001",
    ],
)
def test_invalid_json_number_returns_validation_error(
    client: TestClient, weight: str
) -> None:
    response = client.patch(
        "/colis/1",
        content='{"poids":' + weight + "}",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "poids"]


def test_patch_schema_allows_omission_but_not_null(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    patch = schemas["ColisPatch"]
    assert not patch.get("required")
    assert patch["additionalProperties"] is False
    for field in patch["properties"].values():
        assert all(
            option.get("type") != "null" for option in field.get("anyOf", [field])
        )
