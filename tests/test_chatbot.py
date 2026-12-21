import json
from collections.abc import Iterator
from functools import partial
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import app


@pytest.fixture
def settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for field in Settings.model_fields:
        if field.startswith("postgres_"):
            monkeypatch.setenv(
                field.upper(), "5432" if field.endswith("port") else "example"
            )


@pytest.fixture
def upstream(settings_env: None, monkeypatch: pytest.MonkeyPatch) -> Mock:
    handler = Mock()
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        partial(httpx.AsyncClient, transport=httpx.MockTransport(handler)),
    )
    return handler


@pytest.fixture
def api(upstream: Mock) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


def test_support(
    api: TestClient,
    upstream: Mock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("RELAY_DESK_BASE_URL", "https://support.example.org/v1/")
    monkeypatch.setenv("RELAY_DESK_MODEL", "example-model")
    monkeypatch.setenv("RELAY_DESK_TIMEOUT", "12")
    monkeypatch.setenv("RELAY_DESK_MAX_TOKENS", "100")
    upstream.return_value = httpx.Response(
        200, json={"choices": [{"message": {"content": " Check tracking. "}}]}
    )
    response = api.post("/chatbot", json={"message": "  Where is my delivery? "})
    assert response.status_code == 200
    assert response.json() == {"answer": "Check tracking."}
    upstream.assert_called_once()
    request = upstream.call_args.args[0]
    assert request.method == "POST"
    assert str(request.url) == "https://support.example.org/v1/chat/completions"
    assert request.extensions["timeout"]["connect"] == 5
    assert request.extensions["timeout"]["read"] == 12
    assert json.loads(request.content) == {
        "model": "example-model",
        "messages": [{"role": "user", "content": "Where is my delivery?"}],
        "temperature": 0,
        "max_tokens": 100,
        "stop_token_ids": [151645, 151643],
    }
    assert "Where is my delivery?" not in caplog.text
    assert "Check tracking." not in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": ""},
        {"message": "  "},
        {"message": None},
        {"message": "test", "id": 3},
        {"message": "é" * 321},
    ],
)
def test_invalid_message(api: TestClient, upstream: Mock, body: dict) -> None:
    assert api.post("/chatbot", json=body).status_code == 422
    upstream.assert_not_called()


@pytest.mark.parametrize(
    "failure,status",
    [
        (httpx.ConnectError("private"), 503),
        (httpx.ReadTimeout("private"), 504),
        (httpx.Response(503, text="private"), 503),
        (httpx.Response(500, text="private"), 502),
        (httpx.Response(200, text="private"), 502),
        (httpx.Response(200, json={"choices": []}), 502),
        (httpx.Response(200, json={"choices": [{"message": {}}]}), 502),
        (httpx.Response(200, json={"choices": [{"message": {"content": None}}]}), 502),
        (httpx.Response(200, json={"choices": [{"message": {"content": "  "}}]}), 502),
    ],
)
def test_upstream_failure(
    api: TestClient, upstream: Mock, failure: Exception | httpx.Response, status: int
) -> None:
    if isinstance(failure, Exception):
        upstream.side_effect = failure
    else:
        upstream.return_value = failure
    response = api.post("/chatbot", json={"message": "é" * 320})
    assert response.status_code == status
    assert set(response.json()) == {"detail"}
    assert "private" not in response.text
    assert api.get("/health").json() == {"status": "Healthy"}
    upstream.assert_called_once()


@pytest.mark.parametrize("tokens", [0, 257])
def test_token_limit(settings_env: None, tokens: int) -> None:
    with pytest.raises(ValidationError, match="relay_desk_max_tokens"):
        Settings(relay_desk_max_tokens=tokens)


def test_windows_relay_default(
    settings_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("RELAY_DESK_BASE_URL", raising=False)
    assert (
        str(Settings(_env_file=None).relay_desk_base_url) == "http://127.0.0.1:18000/v1"
    )


def test_base_url_rejects_query(settings_env: None) -> None:
    with pytest.raises(ValidationError, match="relay_desk_base_url"):
        Settings(relay_desk_base_url="https://support.example.org/v1?debug=true")
