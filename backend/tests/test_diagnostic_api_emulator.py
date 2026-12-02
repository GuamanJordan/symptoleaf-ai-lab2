from concurrent.futures import ThreadPoolExecutor
from secrets import token_bytes
from threading import Barrier
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth, firestore
from google.cloud.firestore_v1 import FieldFilter
from pydantic import SecretBytes

from app.config.settings import Settings
from app.main import create_app

pytestmark = pytest.mark.emulator
PATH = "/api/diagnosticos"
INPUT = {"plant_name": "Tomate", "disease_name": "Saludable", "confidence": 0.9}


@pytest.fixture
def api():
    settings = Settings(
        _env_file=None, app_env="test", cursor_signing_key=SecretBytes(token_bytes(32))
    )
    app = create_app(settings)
    with TestClient(app) as client:
        firebase_app = app.state.firebase_app
        db = firestore.client(app=firebase_app)
        users = []
        sign_up_url = (
            f"http://{settings.firebase_auth_emulator_host}"
            "/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo-key"
        )

        def account(*, profile=True):
            response = httpx.post(
                sign_up_url,
                json={
                    "email": f"j4-{uuid4().hex}@example.com",
                    "password": uuid4().hex,
                    "returnSecureToken": True,
                },
                timeout=10,
            )
            assert response.status_code == 200
            session = response.json()
            uid = session["localId"]
            users.append(uid)
            if profile:
                db.collection("users").document(uid).create({"is_synthetic": True})
            return uid, {"Authorization": f"Bearer {session['idToken']}"}

        try:
            yield client, db, account
        finally:
            for uid in users:
                for snapshot in db.collection("diagnostics").where(
                    filter=FieldFilter("user_id", "==", uid)
                ).stream():
                    snapshot.reference.delete()
                db.collection("users").document(uid).delete()
                auth.delete_user(uid, app=firebase_app)


def test_crud_pagination_and_owner_isolation_with_firestore(api):
    client, db, account = api
    owner, owner_headers = account()
    _, other_headers = account()
    _, no_profile_headers = account(profile=False)

    assert client.get(PATH).status_code == 401
    assert client.post(PATH, json=INPUT, headers=no_profile_headers).status_code == 409
    protected = client.post(PATH, json=INPUT | {"user_id": owner}, headers=owner_headers)
    assert protected.status_code == 400

    first = client.post(PATH, json=INPUT, headers=owner_headers)
    assert first.status_code == 201
    first_item = first.json()
    location = first.headers["Location"]
    assert location == f"{PATH}/{first_item['id']}"
    stored = db.collection("diagnostics").document(first_item["id"]).get().to_dict()
    assert stored["user_id"] == owner and stored["estado"] == "ACTIVO"

    second = client.post(PATH, json=INPUT | {"plant_name": "Papa"}, headers=owner_headers)
    foreign = client.post(PATH, json=INPUT, headers=other_headers)
    assert second.status_code == foreign.status_code == 201
    page = client.get(PATH, params={"limit": 1}, headers=owner_headers).json()
    assert len(page["items"]) == 1
    cursor = page["next_cursor"]
    assert cursor
    params = {"limit": 1, "cursor": cursor}
    tail = client.get(PATH, params=params, headers=owner_headers).json()
    assert {row["id"] for row in page["items"] + tail["items"]} == {
        first_item["id"], second.json()["id"]
    }
    assert tail["next_cursor"] is None
    assert client.get(PATH, params=params, headers=other_headers).status_code == 400
    assert client.get(location, headers=other_headers).status_code == 404
    assert client.put(location, json=INPUT, headers=other_headers).status_code == 404
    assert client.patch(f"{location}/baja", headers=other_headers).status_code == 404

    updated = client.put(location, json=INPUT | {"plant_name": "Manzana"}, headers=owner_headers)
    assert updated.status_code == 200
    assert updated.json()["plant_name"] == "Manzana"
    assert updated.json()["created_at"] == first_item["created_at"]


def test_simultaneous_http_requests_result_in_one_baja(api):
    client, db, account = api
    _, headers = account()
    created = client.post(PATH, json=INPUT, headers=headers)
    assert created.status_code == 201
    location = created.headers["Location"]
    together = Barrier(2, timeout=10)

    def deactivate():
        together.wait()
        return client.patch(f"{location}/baja", headers=headers)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(deactivate) for _ in range(2)]
        responses = [future.result(timeout=150) for future in futures]
    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(response for response in responses if response.status_code == 200)
    assert winner.json()["estado"] == "BAJA"
    document = db.collection("diagnostics").document(created.json()["id"])
    assert document.get().to_dict()["estado"] == "BAJA"
    assert client.get(location, headers=headers).json()["estado"] == "BAJA"

    active = client.post(PATH, json=INPUT, headers=headers)
    assert active.status_code == 201
    page = client.get(PATH, params={"estado": "TODOS", "limit": 1}, headers=headers).json()
    assert page["next_cursor"]
    tail = client.get(
        PATH, params={"estado": "TODOS", "cursor": page["next_cursor"]}, headers=headers
    ).json()
    assert {item["estado"] for item in page["items"] + tail["items"]} == {"ACTIVO", "BAJA"}
    assert client.get(
        PATH, params={"cursor": page["next_cursor"]}, headers=headers
    ).status_code == 400
