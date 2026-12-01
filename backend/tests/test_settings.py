import json

import pytest
from pydantic import ValidationError

from app.config import settings as configuration
from app.config.settings import Settings


def test_local_defaults_are_emulated_without_cloud_credentials():
    settings = Settings(_env_file=None)
    assert settings.firebase_project_id == "demo-symptoleaf-g3"
    assert settings.firestore_emulator_host == "127.0.0.1:8080"
    assert settings.firebase_auth_emulator_host == "127.0.0.1:9099"
    assert settings.google_cloud_project == settings.firebase_project_id
    assert settings.google_application_credentials is None


@pytest.mark.parametrize("environment", ["local", "test"])
def test_local_and_test_reject_real_project(environment):
    with pytest.raises(ValidationError, match="proyecto demo-"):
        Settings(_env_file=None, app_env=environment, firebase_project_id="real-project-g3")


def test_project_variables_must_match():
    with pytest.raises(ValidationError, match="deben coincidir"):
        Settings(_env_file=None, google_cloud_project="different-project")


def test_unknown_environment_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production")


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://127.0.0.1:8080",
        "127.0.0.1",
        "127.0.0.1:0",
        "127.0.0.1:65536",
        "example.com:8080",
        "0.0.0.0:8080",
        "127.0.0.1:8080/path",
        "user@localhost:8080",
        "127.0.0.1:8080?",
        "127.0.0.1:8080#",
        "@127.0.0.1:8080",
        "127.0.0.1:8080?query",
        "127.0.0.1:8080#fragment",
        "127.0.0.1:8080\n",
        "127.0.0.1:8080\t",
        "\t127.0.0.1:8080",
        "127.0.0.1:8080 ",
        "127.0.0.1:+8080",
        "127.0.0.1:８０８０",
        "127.0.0.1:8080:",
        "127.0.0.1:8080/",
        "[::1]:8080?",
        "[::1]:8080#",
        "@[::1]:8080",
        "::1:8080",
        "[::1]8080",
        "[::1]:",
        "[::2]:8080",
        "[::1]:65536",
        "[::1]:0",
        "127.000.0.1:8080",
        "",
    ],
)
@pytest.mark.parametrize("emulator", ["firestore_emulator_host", "firebase_auth_emulator_host"])
def test_emulators_cannot_connect_to_external_or_malformed_destinations(endpoint, emulator):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{emulator: endpoint})


@pytest.mark.parametrize(
    "endpoint",
    [
        "127.0.0.1:8080",
        "localhost:9099",
        "LOCALHOST:9099",
        "[::1]:8080",
        "[0:0:0:0:0:0:0:1]:9099",
        "127.0.0.1:1",
        "127.0.0.1:65535",
    ],
)
@pytest.mark.parametrize("emulator", ["firestore_emulator_host", "firebase_auth_emulator_host"])
def test_valid_loopback_endpoints_are_preserved(endpoint, emulator):
    settings = Settings(_env_file=None, **{emulator: endpoint})
    assert getattr(settings, emulator) == endpoint


def test_local_rejects_cloud_credentials():
    with pytest.raises(ValidationError, match="credenciales cloud"):
        Settings(_env_file=None, google_application_credentials="private-key.json")


@pytest.mark.parametrize("environment", ["dev", "staging", "prod"])
@pytest.mark.parametrize("emulator", ["firestore_emulator_host", "firebase_auth_emulator_host"])
def test_cloud_rejects_either_emulator_host(environment, emulator):
    with pytest.raises(ValidationError, match="no admiten hosts"):
        Settings(_env_file=None, app_env=environment, **{emulator: "127.0.0.1:8080"})


@pytest.mark.parametrize("environment", ["dev", "staging", "prod"])
def test_unregistered_cloud_destinations_are_blocked(environment):
    with pytest.raises(ValidationError, match="no está registrado"):
        Settings(_env_file=None, app_env=environment, firebase_project_id="unregistered-project")


@pytest.fixture
def project_registry(tmp_path, monkeypatch):
    path = tmp_path / "firebase-projects.json"
    path.write_text(
        json.dumps(
            {
                "dev": "symptoleaf-g3-dev",
                "staging": "symptoleaf-g3-staging",
                "prod": "symptoleaf-g3-prod",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(configuration, "REGISTRY_PATH", path)
    return path


@pytest.mark.parametrize("environment", ["dev", "staging", "prod"])
def test_cloud_accepts_only_its_registered_project(project_registry, environment):
    settings = Settings(
        _env_file=None, app_env=environment, firebase_project_id=f"symptoleaf-g3-{environment}"
    )
    assert settings.firestore_emulator_host is None
    assert settings.firebase_auth_emulator_host is None


def test_cross_environment_project_is_rejected(project_registry):
    with pytest.raises(ValidationError, match="no está registrado"):
        Settings(_env_file=None, app_env="staging", firebase_project_id="symptoleaf-g3-prod")


def test_cloud_environments_must_not_share_a_project(project_registry):
    project_registry.write_text(
        json.dumps({"dev": "shared-project", "staging": "shared-project", "prod": None}),
        encoding="utf-8",
    )
    with pytest.raises(ValidationError, match="proyectos distintos"):
        Settings(_env_file=None, app_env="dev", firebase_project_id="shared-project")


def test_invalid_registry_fails_closed(project_registry):
    project_registry.write_text("not json", encoding="utf-8")
    with pytest.raises(ValidationError, match="registro de proyectos"):
        Settings(_env_file=None, app_env="dev", firebase_project_id="symptoleaf-g3-dev")


def test_environment_variables_are_validated(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "real-project")
    with pytest.raises(ValidationError, match="proyecto demo-"):
        Settings(_env_file=None)


def test_cursor_signing_key_is_read_as_a_masked_secret(monkeypatch):
    value = "x" * 32
    monkeypatch.setenv("CURSOR_SIGNING_KEY", value)
    settings = Settings(_env_file=None)
    assert settings.cursor_signing_key is not None
    assert settings.cursor_signing_key.get_secret_value() == value.encode()
    assert value not in repr(settings)


def test_cursor_signing_key_rejects_short_values(monkeypatch):
    monkeypatch.setenv("CURSOR_SIGNING_KEY", "short")
    with pytest.raises(ValidationError, match="cursor_signing_key"):
        Settings(_env_file=None)
