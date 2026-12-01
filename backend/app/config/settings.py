"""Validar el destino antes de inicializar Firebase o abrir una conexión."""

import ipaddress
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, SecretBytes, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = ROOT / "config" / "firebase-projects.json"
Environment = Literal["local", "test", "dev", "staging", "prod"]


def loopback_endpoint(value: str) -> str:
    """El Admin SDK espera host:puerto, sin esquema ni destinos externos."""
    try:
        endpoint = re.fullmatch(
            r"(?P<host>localhost|[0-9.]+|\[[0-9a-f:]+\]):(?P<port>[0-9]{1,5})",
            value,
            flags=re.IGNORECASE,
        )
        if endpoint is None:
            raise ValueError
        host = endpoint["host"].removeprefix("[").removesuffix("]")
        if not 1 <= int(endpoint["port"]) <= 65535:
            raise ValueError
        if host.lower() != "localhost" and not ipaddress.ip_address(host).is_loopback:
            raise ValueError
    except ValueError as exc:
        raise ValueError("El emulador debe usar host loopback:puerto, sin http://") from exc
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", env_file_encoding="utf-8", extra="forbid", hide_input_in_errors=True
    )

    app_env: Environment = "local"
    firebase_project_id: str = "demo-symptoleaf-g3"
    google_cloud_project: str | None = None
    firestore_database_id: Literal["(default)"] = "(default)"
    firestore_emulator_host: str | None = None
    firebase_auth_emulator_host: str | None = None
    google_application_credentials: str | None = None
    cursor_signing_key: Annotated[SecretBytes, Field(min_length=32)] | None = None

    @field_validator("firebase_project_id", "google_cloud_project")
    @classmethod
    def valid_project_id(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", value):
            raise ValueError("El ID de proyecto debe tener de 6 a 30 caracteres válidos")
        return value

    @field_validator("firestore_emulator_host", "firebase_auth_emulator_host")
    @classmethod
    def valid_emulator_host(cls, value: str | None) -> str | None:
        return loopback_endpoint(value) if value is not None else None

    @model_validator(mode="after")
    def validate_destination(self) -> Self:
        if self.google_cloud_project not in (None, self.firebase_project_id):
            raise ValueError("GOOGLE_CLOUD_PROJECT y FIREBASE_PROJECT_ID deben coincidir")
        self.google_cloud_project = self.firebase_project_id

        if self.app_env in ("local", "test"):
            if not self.firebase_project_id.startswith("demo-"):
                raise ValueError("local/test requieren un proyecto demo-, sin recursos cloud")
            if self.google_application_credentials:
                raise ValueError("local/test no admiten credenciales cloud")
            self.firestore_emulator_host = self.firestore_emulator_host or "127.0.0.1:8080"
            self.firebase_auth_emulator_host = self.firebase_auth_emulator_host or "127.0.0.1:9099"
            return self

        if self.firestore_emulator_host is not None or self.firebase_auth_emulator_host is not None:
            raise ValueError("Los ambientes cloud no admiten hosts de emulación")
        try:
            registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError("No se pudo leer el registro de proyectos Firebase") from exc
        if not isinstance(registry, dict):
            raise ValueError("El registro de proyectos debe ser un objeto JSON")
        cloud_ids = [registry.get(env) for env in ("dev", "staging", "prod")]
        configured = [value for value in cloud_ids if value is not None]
        if any(not isinstance(value, str) or not value for value in configured):
            raise ValueError("Los proyectos registrados deben ser IDs válidos o null")
        if len(set(configured)) != len(configured):
            raise ValueError("Los ambientes cloud deben usar proyectos distintos")
        expected = registry.get(self.app_env)
        if not expected or expected != self.firebase_project_id:
            raise ValueError("El proyecto no está registrado para el ambiente solicitado")
        if self.firebase_project_id.startswith("demo-"):
            raise ValueError("Un ambiente cloud no puede usar un proyecto demo-")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
