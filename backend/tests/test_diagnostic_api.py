from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth

from app.config.settings import Settings
from app.domain.diagnostic import DiagnosticPage
from app.main import create_app
from app.repository.diagnostics import InvalidDiagnosticCursor
from app.service.diagnostics import DiagnosticService

PATH = "/api/diagnosticos"
PAYLOAD = {"plant_name": "Tomate", "disease_name": "Saludable", "confidence": 0.9}


class MemoryRepository:
    def __init__(self):
        self.records = {}
        self.lock = Lock()

    def create(self, diagnostic):
        assert diagnostic.id not in self.records
        self.records[diagnostic.id] = diagnostic
        return diagnostic

    def get_owned(self, id, owner_uid, transaction=None):
        item = self.records.get(id)
        return item if item and item.user_id == owner_uid else None

    def list_owned(self, owner_uid, estado, limit, cursor):
        if cursor is not None:
            raise InvalidDiagnosticCursor()
        items = (
            row for row in self.records.values()
            if row.user_id == owner_uid and row.estado == estado
        )
        return DiagnosticPage(items=tuple(items)[:limit])

    def save(self, diagnostic, transaction):
        assert transaction is self.lock and self.lock.locked()
        self.records[diagnostic.id] = diagnostic

    def run_transaction(self, callback):
        with self.lock:
            return callback(self.lock)


def authorization(uid):
    return {"Authorization": f"Bearer {uid}"}


@pytest.fixture
def client(monkeypatch):
    def verify(token, *, app):
        assert app.project_id == "demo-symptoleaf-g3"
        if token == "invalid":
            raise auth.InvalidIdTokenError("invalid")
        return {"uid": token, "exp": int(time()) + (-10 if token == "expired" else 300)}

    monkeypatch.setattr(auth, "verify_id_token", verify)
    app = create_app(
        Settings(_env_file=None, app_env="test"),
        diagnostic_service_factory=lambda _: DiagnosticService(
            MemoryRepository(), lambda uid: uid in {"alice", "bob"}
        ),
    )
    with TestClient(app) as opened:
        yield opened


def test_create_update_list_and_deactivate(client):
    headers = authorization("alice")
    created = client.post(PATH, json=PAYLOAD | {"treatment": "Sintético"}, headers=headers)
    assert created.status_code == 201
    item = created.json()
    location = created.headers["Location"]
    assert location == f"{PATH}/{item['id']}"
    assert item["user_id"] == "alice" and item["is_synthetic"] is True
    assert item["dataset_id"] is None and item["estado"] == "ACTIVO"
    assert item["created_at"].endswith("Z")
    assert client.get(PATH, headers=headers).json() == {"items": [item], "next_cursor": None}
    assert client.get(PATH, headers=authorization("bob")).json()["items"] == []
    updated = client.put(location, json=PAYLOAD, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["treatment"] is None
    assert updated.json()["created_at"] == item["created_at"]
    deactivated = client.patch(f"{location}/baja", headers=headers)
    assert deactivated.status_code == 200
    assert deactivated.json()["estado"] == "BAJA"
    assert client.get(PATH, headers=headers).json()["items"] == []
    assert client.get(f"{PATH}?estado=BAJA", headers=headers).json()["items"] == [
        deactivated.json()
    ]
    assert client.get(location, headers=headers).status_code == 200
    assert client.put(location, json=PAYLOAD, headers=headers).status_code == 409
    assert client.patch(f"{location}/baja", headers=headers).status_code == 409


@pytest.mark.parametrize("headers", [{}, authorization("invalid"), authorization("expired")])
def test_rejects_missing_invalid_and_expired_credentials(client, headers):
    response = client.get(PATH, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.headers["content-type"] == "application/problem+json"


def test_cannot_access_another_owner_and_absent_looks_the_same(client):
    created = client.post(PATH, json=PAYLOAD, headers=authorization("alice"))
    location = created.headers["Location"]
    headers = authorization("bob")
    absent = client.get(f"{PATH}/{uuid4()}", headers=headers)
    foreign = client.get(location, headers=headers)
    assert absent.status_code == foreign.status_code == 404
    assert foreign.json() | {"instance": absent.json()["instance"]} == absent.json()
    assert client.put(location, json=PAYLOAD, headers=headers).status_code == 404
    assert client.patch(f"{location}/baja", headers=headers).status_code == 404


def test_bad_inputs_and_missing_profile(client):
    headers = authorization("alice")
    invalid = client.post(PATH, json=PAYLOAD | {"user_id": "bob"}, headers=headers)
    assert invalid.status_code == 400
    assert invalid.headers["content-type"] == "application/problem+json"
    assert invalid.json()["status"] == 400
    assert client.get(f"{PATH}?limit=101", headers=headers).status_code == 400
    assert client.get(f"{PATH}?cursor=invalid", headers=headers).status_code == 400
    assert client.post(PATH, json=PAYLOAD, headers=authorization("no-profile")).status_code == 409


def test_only_one_concurrent_deactivation_succeeds(client):
    headers = authorization("alice")
    item = client.post(PATH, json=PAYLOAD, headers=headers)
    url = f"{item.headers['Location']}/baja"

    def deactivate():
        return client.patch(url, headers=headers).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        statuses = [workers.submit(deactivate) for _ in range(2)]
        assert sorted(result.result() for result in statuses) == [200, 409]
