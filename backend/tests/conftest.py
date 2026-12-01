import os

import pytest

from app.config.settings import get_settings

CONFIG_VARIABLES = (
    "APP_ENV",
    "FIREBASE_PROJECT_ID",
    "GOOGLE_CLOUD_PROJECT",
    "GCLOUD_PROJECT",
    "FIRESTORE_DATABASE_ID",
    "FIRESTORE_EMULATOR_HOST",
    "FIREBASE_AUTH_EMULATOR_HOST",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "CURSOR_SIGNING_KEY",
)


@pytest.fixture(autouse=True)
def isolated_configuration(monkeypatch, request):
    if request.node.get_closest_marker("emulator"):
        if not os.environ.get("FIRESTORE_EMULATOR_HOST"):
            pytest.fail("Ejecutar con npm run verify: faltan los emuladores")
        if not os.environ.get("FIREBASE_AUTH_EMULATOR_HOST"):
            pytest.fail("Ejecutar con npm run verify: falta Auth Emulator")
    else:
        for variable in CONFIG_VARIABLES:
            monkeypatch.delenv(variable, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
