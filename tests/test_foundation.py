import logging
import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import configure_logging
from app.db import session as db
from app.db.session import SessionDep


def test_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
    env = tmp_path / ".env"
    env.write_text(
        "POSTGRES_HOST=localhost\nPOSTGRES_PORT=5432\nPOSTGRES_DB=example\n"
        "POSTGRES_USER=example\nPOSTGRES_PASSWORD=test@value/%\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("POSTGRES_PORT", "55432")
    settings = Settings(_env_file=env)
    url = settings.database_url
    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database) == ("localhost", 55432, "example")
    assert url.password == "test@value/%"
    assert url.password not in repr(settings)
    assert url.password not in str(url)
    monkeypatch.setenv("POSTGRES_PASSWORD", "")
    with pytest.raises(ValidationError):
        Settings(_env_file=env)


def test_logging_configuration(caplog: pytest.LogCaptureFixture) -> None:
    configure_logging()
    logging.getLogger("app").info("Logging configured")
    assert "Logging configured" in caplog.messages


def test_request_session_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    sessions = [MagicMock(spec=Session), MagicMock(spec=Session)]
    for session in sessions:
        session.__enter__.return_value = session
    factory = MagicMock(side_effect=sessions)
    monkeypatch.setattr(db, "get_session_factory", lambda: factory)
    api = FastAPI()

    @api.get("/")
    def probe(first: SessionDep, second: SessionDep) -> bool:
        return first is second

    with TestClient(api) as client:
        for session in sessions:
            assert client.get("/").json() is True
            session.__exit__.assert_called_once()
            session.commit.assert_not_called()
    assert factory.call_count == 2


@pytest.mark.skipif(
    os.getenv("SDMS_TEST_POSTGRES") != "1", reason="Requires local PostgreSQL"
)
@pytest.mark.parametrize("fail", [False, True])
def test_postgres_request_rollback(monkeypatch: pytest.MonkeyPatch, fail: bool) -> None:
    api = FastAPI()
    engine = db.get_engine()
    assert engine.hide_parameters
    factory = db.get_session_factory()
    with factory() as session:
        assert session.get_bind() is engine

    @api.get("/")
    def probe(session: SessionDep) -> str:
        session.execute(text("CREATE TEMP TABLE sdms_tx_probe (id int)"))
        session.execute(text("INSERT INTO pg_temp.sdms_tx_probe VALUES (1)"))
        assert session.scalar(text("SELECT id FROM pg_temp.sdms_tx_probe")) == 1
        if fail:
            raise RuntimeError("test failure")
        return session.scalar(text("SELECT current_database()"))

    # Inspect the same physical connection after the request ends.
    with engine.connect() as connection, TestClient(api) as client:

        def bound_session() -> Session:
            return factory(bind=connection)

        monkeypatch.setattr(db, "get_session_factory", lambda: bound_session)
        if fail:
            with pytest.raises(RuntimeError, match="test failure"):
                client.get("/")
        else:
            assert client.get("/").json() == Settings().postgres_db
        assert not connection.in_transaction()
        assert (
            connection.scalar(text("SELECT to_regclass('pg_temp.sdms_tx_probe')"))
            is None
        )
