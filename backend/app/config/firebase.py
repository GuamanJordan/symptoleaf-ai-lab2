"""Inicialización diferida: local/test nunca descubren credenciales cloud."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

import firebase_admin
from firebase_admin import credentials
from google.auth.credentials import AnonymousCredentials

from app.config.settings import Settings


class EmulatorCredentials(credentials.Base):
    def get_credential(self) -> AnonymousCredentials:
        return AnonymousCredentials()


@contextmanager
def firebase_runtime(settings: Settings) -> Iterator[firebase_admin.App]:
    """Un proceso ejecuta un solo ambiente; restaura sus variables al terminar."""
    updates = {
        "GOOGLE_CLOUD_PROJECT": settings.firebase_project_id,
        "GCLOUD_PROJECT": settings.firebase_project_id,
        "FIRESTORE_EMULATOR_HOST": settings.firestore_emulator_host,
        "FIREBASE_AUTH_EMULATOR_HOST": settings.firebase_auth_emulator_host,
        "GOOGLE_APPLICATION_CREDENTIALS": settings.google_application_credentials,
    }
    previous = {key: os.environ.get(key) for key in updates}
    firebase_app = None
    try:
        for key, value in updates.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        credential = EmulatorCredentials() if settings.app_env in ("local", "test") else None
        firebase_app = firebase_admin.initialize_app(
            credential=credential,
            options={"projectId": settings.firebase_project_id},
            name=f"symptoleaf-{uuid4().hex}",
        )
        yield firebase_app
    finally:
        if firebase_app is not None:
            firebase_admin.delete_app(firebase_app)
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
