import os

import firebase_admin
import pytest
from fastapi.testclient import TestClient
from google.auth.credentials import AnonymousCredentials

from app.config.firebase import firebase_runtime
from app.config.settings import Settings
from app.main import create_app


def test_health_and_swagger_are_available_without_contacting_cloud():
    application = create_app(Settings(_env_file=None, app_env="test"))
    with TestClient(application) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/docs").status_code == 200
        specification = client.get("/openapi.json").json()
        paths = specification["paths"]
        assert "/health" in paths
        create = paths["/api/diagnosticos"]["post"]
        assert create["security"] == [{"HTTPBearer": []}]
        assert "application/problem+json" in create["responses"]["400"]["content"]
        assert "422" not in create["responses"]
        assert client.get("/api/diagnosticos").status_code == 401
        for result, status in (
            (client.get("/ruta-inexistente"), 404),
            (client.post("/health"), 405),
        ):
            assert result.status_code == status
            assert result.headers["content-type"] == "application/problem+json"
            assert result.json()["status"] == status
            if status == 405:
                assert result.headers["Allow"] == "GET"
        assert isinstance(
            application.state.firebase_app.credential.get_credential(), AnonymousCredentials
        )


def test_firebase_runtime_restores_environment_and_releases_app(monkeypatch):
    monkeypatch.setenv("GCLOUD_PROJECT", "previous-project")
    settings = Settings(_env_file=None, app_env="test")
    with pytest.raises(RuntimeError, match="application failed"):
        with firebase_runtime(settings) as firebase_app:
            name = firebase_app.name
            assert os.environ["FIRESTORE_EMULATOR_HOST"] == "127.0.0.1:8080"
            assert os.environ["GCLOUD_PROJECT"] == "demo-symptoleaf-g3"
            raise RuntimeError("application failed")
    assert os.environ["GCLOUD_PROJECT"] == "previous-project"
    assert "FIRESTORE_EMULATOR_HOST" not in os.environ
    with pytest.raises(ValueError):
        firebase_admin.get_app(name)
