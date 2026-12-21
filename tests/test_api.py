from collections.abc import Iterator
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app import mock_data
from app.main import app

PARCEL = {"description": "Box", "poids": 1.5, "ville_destination": "Fes"}
REPLACEMENT = {**PARCEL, "priorite": "basse"}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(mock_data, "colis", deepcopy(mock_data.colis))
    with TestClient(app) as test_client:
        yield test_client


def test_root_and_health(client: TestClient) -> None:
    for path, expected in [
        ("/", {"message": "Welcome To SDMS"}),
        ("/health", {"status": "Healthy"}),
    ]:
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == expected


def test_retrieve_parcels(client: TestClient) -> None:
    assert client.get("/colis").json() == mock_data.colis
    assert client.get("/colis/1").json() == mock_data.colis[0]
    assert client.get("/colis/abc").status_code == 422


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH"])
def test_missing_parcel(client: TestClient, method: str) -> None:
    before = deepcopy(mock_data.colis)
    body = None if method == "GET" else REPLACEMENT
    response = client.request(method, "/colis/999", json=body)
    assert response.status_code == 404
    assert response.json() == {"detail": "Colis introuvable."}
    assert mock_data.colis == before


def test_combined_filters(client: TestClient) -> None:
    params = {"statut": "cree", "priorite": "haute", "ville_destination": "Safi"}
    assert client.get("/colis", params=params).json() == [mock_data.colis[0]]
    for field, value in [
        ("statut", "livre"),
        ("priorite", "basse"),
        ("ville_destination", "Rabat"),
    ]:
        assert client.get("/colis", params={**params, field: value}).json() == []


@pytest.mark.parametrize("field", ["statut", "priorite"])
def test_invalid_filter(client: TestClient, field: str) -> None:
    assert client.get("/colis", params={field: "unknown"}).status_code == 422


def test_create_defaults_and_storage(client: TestClient) -> None:
    next_id = max(row["id"] for row in mock_data.colis) + 1
    response = client.post("/colis", json=PARCEL)
    assert response.status_code == 201
    expected = {**PARCEL, "id": next_id, "statut": "cree", "priorite": "normale"}
    assert response.json() == expected
    assert client.get(f"/colis/{next_id}").json() == expected
    assert type(mock_data.colis[-1]["priorite"]) is str


def test_replace_parcel(client: TestClient) -> None:
    original = client.get("/colis/2").json()
    response = client.put("/colis/2", json=REPLACEMENT)
    assert response.status_code == 200
    assert response.json() == {**original, **REPLACEMENT}
    assert client.get("/colis/2").json() == response.json()


@pytest.mark.parametrize("changes", [{}, {"poids": 4}, {"priorite": "haute"}])
def test_patch_only_submitted_fields(client: TestClient, changes: dict) -> None:
    original = client.get("/colis/2").json()
    mock_data.colis[1]["id_livreur"] = None
    response = client.patch("/colis/2", json=changes)
    assert response.status_code == 200
    assert response.json() == {**original, **changes}
    assert mock_data.colis[1] == {**original, **changes, "id_livreur": None}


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
        {"statut": "livre"},
        *({field: None} for field in REPLACEMENT),
    ],
)
def test_invalid_write_is_atomic(
    client: TestClient, method: str, invalid: dict
) -> None:
    before = deepcopy(mock_data.colis)
    path = "/colis" if method == "POST" else "/colis/1"
    response = client.request(method, path, json={**REPLACEMENT, **invalid})
    assert response.status_code == 422
    assert mock_data.colis == before


def test_put_requires_priority(client: TestClient) -> None:
    before = deepcopy(mock_data.colis)
    assert client.put("/colis/1", json=PARCEL).status_code == 422
    assert mock_data.colis == before


@pytest.mark.parametrize("weight", ["1e999", "Infinity", "-Infinity", "NaN"])
def test_nonfinite_json_number_returns_validation_error(
    client: TestClient, weight: str
) -> None:
    before = deepcopy(mock_data.colis)
    response = client.patch(
        "/colis/1",
        content='{"poids":' + weight + "}",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "poids"]
    assert mock_data.colis == before


def test_patch_schema_allows_omission_but_not_null(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    patch = schemas["ColisPatch"]
    assert not patch.get("required")
    assert patch["additionalProperties"] is False
    for field in patch["properties"].values():
        assert all(
            option.get("type") != "null" for option in field.get("anyOf", [field])
        )
