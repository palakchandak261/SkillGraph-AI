"""
Pytest configuration: provides a lightweight in-memory SQLite database for all tests.
Avoids disk-space issues when C: is full (SQLite WAL/temp writes go to TEMP dir).
"""
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Point temp files to D: so SQLite does not choke when C: is full
os.environ["TEMP"] = "D:\\Temp"
os.environ["TMP"] = "D:\\Temp"
os.makedirs("D:\\Temp", exist_ok=True)

from backend.app.main import app
from backend.app.db.database import Base, get_db
from backend.app.db import models  # noqa: F401

TEST_DATABASE_URL = "sqlite://"   # pure in-memory, no file on disk

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="session")
def client(setup_test_database):
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
