from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

from app.main import app
from app.db import session as db
from app.db.session import build_engine, get_engine


@contextmanager
def disposable_database() -> Iterator[Engine]:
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


@pytest.fixture(scope="module")
def database() -> Iterator[Engine]:
    with disposable_database() as engine:
        yield engine


@pytest.fixture
def api_database() -> Iterator[Engine]:
    with disposable_database() as engine:
        yield engine


@pytest.fixture
def client(
    api_database: Engine, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    factory = sessionmaker(api_database)
    monkeypatch.setattr(db, "get_session_factory", lambda: factory)
    with TestClient(app) as client:
        yield client
