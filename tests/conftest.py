import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, text


def pytest_addoption(parser):
    parser.addoption("--require-postgres", action="store_true", default=False)


@pytest.fixture(params=["sqlite", "postgresql"])
def database(request, tmp_path):
    """Each test owns a SQLite file or a uniquely named PostgreSQL schema."""
    if request.param == "sqlite":
        url = f"sqlite+pysqlite:///{tmp_path / 'tickets.db'}"
        options = {"connect_args": {"check_same_thread": False}}
        admin = None
    else:
        url = os.getenv("TEST_DATABASE_URL")
        if not url and os.getenv("TEST_POSTGRES_HOST"):
            url = URL.create(
                "postgresql+psycopg", username="mda_test",
                password=os.environ["TEST_POSTGRES_PASSWORD"],
                host=os.environ["TEST_POSTGRES_HOST"], database="mda_test",
            )
        if not url:
            if request.config.getoption("--require-postgres"):
                pytest.fail("TEST_DATABASE_URL es obligatoria con --require-postgres")
            pytest.skip("Definir TEST_DATABASE_URL para probar PostgreSQL")
        schema = f"mda_test_{uuid4().hex}"
        admin = create_engine(url)
        with admin.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        options = {"connect_args": {"options": f"-csearch_path={schema}"}}

    engines = []

    def new_engine():
        engine = create_engine(url, **options)
        engines.append(engine)
        return engine

    try:
        yield new_engine
    finally:
        for engine in engines:
            engine.dispose()
        if admin is not None:
            try:
                with admin.begin() as connection:
                    connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            finally:
                admin.dispose()


@pytest.fixture
def client(database):
    from app.main import create_app

    with TestClient(create_app(engine=database())) as test_client:
        yield test_client
