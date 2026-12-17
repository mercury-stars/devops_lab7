import os
import pytest
import sqlalchemy
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_NAME", "postgres")

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

_orig_create_engine = sqlalchemy.create_engine
sqlalchemy.create_engine = lambda *args, **kwargs: test_engine
try:
    from user_backend.__main__ import app
    from user_backend.models.base import Base
    import user_backend.db.session as db_session
finally:
    sqlalchemy.create_engine = _orig_create_engine

client = TestClient(app)
BASE_URL = "/api/v1/users"


@pytest.fixture(autouse=True)
def setup_test_db(monkeypatch):
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(db_session, "engine", test_engine)
    monkeypatch.setattr(db_session, "_session", TestingSessionLocal)
    yield
    Base.metadata.drop_all(bind=test_engine)


def test_create_and_get_user():
    new_user = {"name": "Ivan Ivanov", "age": 20, "male": True}
    create_resp = client.post(f"{BASE_URL}/", json=new_user)
    assert create_resp.status_code == 201
    user_id = create_resp.json()
    assert isinstance(user_id, int)

    get_resp = client.get(f"{BASE_URL}/{user_id}")
    assert get_resp.status_code == 200
    assert get_resp.json() == {
        "id": user_id,
        "name": "Ivan Ivanov",
        "age": 20,
        "male": True,
    }


def test_get_unexisted_user():
    resp = client.get(f"{BASE_URL}/9999")
    assert resp.status_code == 404


def test_get_all_users():
    client.post(f"{BASE_URL}/", json={"name": "User 1", "age": 21, "male": True})
    client.post(f"{BASE_URL}/", json={"name": "User 2", "age": 22, "male": False})

    resp = client.get(f"{BASE_URL}/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_update_user():
    create_resp = client.post(f"{BASE_URL}/", json={"name": "Petr", "age": 25, "male": True})
    user_id = create_resp.json()

    upd_resp = client.put(f"{BASE_URL}/{user_id}", json={"name": "Petr Updated", "age": 26})
    assert upd_resp.status_code == 204

    get_resp = client.get(f"{BASE_URL}/{user_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Petr Updated"
    assert get_resp.json()["age"] == 26


def test_delete_user():
    create_resp = client.post(f"{BASE_URL}/", json={"name": "To Delete", "age": 30, "male": False})
    user_id = create_resp.json()

    del_resp = client.delete(BASE_URL, params={"user_id": user_id})
    assert del_resp.status_code == 204

    check_resp = client.get(f"{BASE_URL}/{user_id}")
    assert check_resp.status_code == 404
