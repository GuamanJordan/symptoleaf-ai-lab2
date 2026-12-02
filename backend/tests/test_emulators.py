"""Prueba real de transporte local J2, sin usuarios ni diagnósticos cloud."""

from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth, firestore

from app.config.settings import Settings
from app.main import create_app

pytestmark = pytest.mark.emulator


def test_auth_token_firestore_connection_and_restrictive_bootstrap_rules():
    settings = Settings(_env_file=None, app_env="test", cursor_signing_key=None)
    assert settings.firebase_project_id == "demo-symptoleaf-g3"
    auth_host = settings.firebase_auth_emulator_host
    firestore_host = settings.firestore_emulator_host
    application = create_app(settings)
    with TestClient(application) as api:
        firebase_app = application.state.firebase_app
        user_id = None
        database = None
        document = None
        try:
            signup = httpx.post(
                f"http://{auth_host}/identitytoolkit.googleapis.com/v1/accounts:signUp",
                params={"key": "demo-key"},
                json={
                    "email": f"j2-{uuid4().hex}@example.com",
                    "password": uuid4().hex,
                    "returnSecureToken": True,
                },
                timeout=15,
            )
            assert signup.status_code == 200
            session = signup.json()
            user_id = session["localId"]
            claims = auth.verify_id_token(session["idToken"], app=firebase_app)
            assert claims["uid"] == user_id
            assert claims["aud"] == settings.firebase_project_id
            headers = {"Authorization": f"Bearer {session['idToken']}"}
            # El servicio permanece deshabilitado sin la clave de firma.
            assert api.get("/api/diagnosticos", headers=headers).status_code == 503

            database = firestore.client(app=firebase_app)
            document = database.collection("j2_connection_probes").document(uuid4().hex)
            document.set({"is_synthetic": True, "probe": "J2"})
            assert document.get().to_dict() == {"is_synthetic": True, "probe": "J2"}

            url = (
                f"http://{firestore_host}/v1/projects/{settings.firebase_project_id}"
                f"/databases/(default)/documents/{document.path}"
            )
            denied = httpx.get(
                url, headers={"Authorization": f"Bearer {session['idToken']}"}, timeout=15
            )
            assert denied.status_code == 403
        finally:
            if document is not None:
                document.delete()
            if database is not None:
                database.close()
            if user_id is not None:
                auth.delete_user(user_id, app=firebase_app)
