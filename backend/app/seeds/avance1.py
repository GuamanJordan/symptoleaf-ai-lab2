"""Carga idempotente y reproducible de datos sintéticos para Auth y Firestore."""

from __future__ import annotations

import json
import secrets
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from firebase_admin import App, auth, firestore
from google.api_core.exceptions import AlreadyExists
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config.firebase import firebase_runtime
from app.config.settings import ROOT, Settings
from app.domain.diagnostic import Diagnostic, DiagnosticStatus
from app.dto.diagnostic import DiagnosticCreate
from app.repository.firestore_diagnostic import (
    FirestoreDiagnosticRepository,
    _diagnostic_from_document,
)

FIXTURE_PATH = Path(__file__).with_name("semillas_avance1.json")
SEED_NAMESPACE = UUID("6b9c2f90-8e4c-4c32-9b1f-3a5b7d9e1001")
DATASET_ID = "avance1-v1"
SCHEMA_VERSION = 1


class SeedSecrets(BaseSettings):
    """Lee contraseñas sintéticas desde entorno o .env.seeds, nunca versionadas."""

    model_config = SettingsConfigDict(
        env_file=ROOT / ".env.seeds",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    seed_password_a: SecretStr = Field(min_length=6)
    seed_password_b: SecretStr = Field(min_length=6)
    seed_password_c: SecretStr = Field(min_length=6)

    def for_account(self, key: str) -> str:
        mapping = {
            "A": self.seed_password_a,
            "B": self.seed_password_b,
            "C": self.seed_password_c,
        }
        return mapping[key].get_secret_value()


@dataclass(frozen=True, slots=True)
class SeedDiagnosticSpec:
    diagnostic: Diagnostic


@dataclass(frozen=True, slots=True)
class SeedAccountSpec:
    key: str
    uid: str
    email: str
    display_name: str
    profile: dict[str, Any]
    diagnostics: tuple[SeedDiagnosticSpec, ...]


@dataclass(slots=True)
class ResourceCounts:
    created: int = 0
    existing: int = 0
    conflicts: int = 0


@dataclass(slots=True)
class DependentResourceCounts(ResourceCounts):
    skipped: int = 0


@dataclass(slots=True)
class SeedReport:
    app_env: str
    firebase_project_id: str
    dataset_id: str
    dry_run: bool
    executed_at: str
    auth_users: ResourceCounts = field(default_factory=ResourceCounts)
    profiles: DependentResourceCounts = field(default_factory=DependentResourceCounts)
    diagnostics: DependentResourceCounts = field(default_factory=DependentResourceCounts)
    conflict_details: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_fixture(path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("dataset_id") != DATASET_ID or raw.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("La fixture no corresponde a avance1-v1 / schema_version 1")
    return raw


def deterministic_uid(app_env: str, project_id: str, account_key: str) -> str:
    scope = f"{app_env}:{project_id}:{DATASET_ID}:user:{account_key}"
    return f"seed-{app_env}-{uuid5(SEED_NAMESPACE, scope).hex[:20]}"


def deterministic_diagnostic_id(app_env: str, project_id: str, diagnostic_key: str) -> str:
    scope = f"{app_env}:{project_id}:{DATASET_ID}:diagnostic:{diagnostic_key}"
    return str(uuid5(SEED_NAMESPACE, scope))


def build_seed_plan(
    settings: Settings, fixture_path: Path = FIXTURE_PATH
) -> tuple[SeedAccountSpec, ...]:
    raw = load_fixture(fixture_path)
    accounts: list[SeedAccountSpec] = []
    for entry in raw["accounts"]:
        key = entry["key"]
        email = entry["email"]
        if not email.endswith("@example.com"):
            raise ValueError(f"La cuenta sintética {key} debe usar dominio @example.com")
        uid = deterministic_uid(settings.app_env, settings.firebase_project_id, key)
        profile = {
            "email": email,
            "display_name": entry["display_name"],
            "account_key": key,
            "is_synthetic": True,
            "dataset_id": DATASET_ID,
            "schema_version": SCHEMA_VERSION,
        }
        diagnostics: list[SeedDiagnosticSpec] = []
        for item in entry["diagnostics"]:
            validated = DiagnosticCreate(
                plant_name=item["plant_name"],
                disease_name=item["disease_name"],
                confidence=item["confidence"],
                treatment=item["treatment"],
                image_url=item["image_url"],
            )
            created_at = datetime.fromisoformat(item["created_at"]).astimezone(UTC)
            diag = Diagnostic(
                id=deterministic_diagnostic_id(
                    settings.app_env, settings.firebase_project_id, item["key"]
                ),
                user_id=uid,
                plant_name=validated.plant_name,
                disease_name=validated.disease_name,
                confidence=validated.confidence,
                treatment=validated.treatment,
                image_url=validated.image_url,
                created_at=created_at,
                updated_at=created_at,
                estado=DiagnosticStatus.ACTIVE,
                schema_version=SCHEMA_VERSION,
                is_synthetic=True,
                dataset_id=DATASET_ID,
            )
            diagnostics.append(SeedDiagnosticSpec(diagnostic=diag))
        accounts.append(
            SeedAccountSpec(
                key=key,
                uid=uid,
                email=email,
                display_name=entry["display_name"],
                profile=profile,
                diagnostics=tuple(diagnostics),
            )
        )
    return tuple(accounts)


def validate_seed_target(settings: Settings, *, synthetic_mode: bool) -> None:
    if settings.app_env == "prod" and not synthetic_mode:
        raise ValueError(
            "El ambiente prod requiere --synthetic-mode explícito para cargar semillas sintéticas"
        )


def _normalize_diagnostic(diagnostic: Diagnostic) -> Diagnostic:
    return Diagnostic(
        id=diagnostic.id,
        user_id=diagnostic.user_id,
        plant_name=diagnostic.plant_name,
        disease_name=diagnostic.disease_name,
        confidence=diagnostic.confidence,
        treatment=diagnostic.treatment,
        image_url=diagnostic.image_url,
        created_at=diagnostic.created_at.astimezone(UTC),
        updated_at=diagnostic.updated_at.astimezone(UTC),
        estado=diagnostic.estado,
        schema_version=diagnostic.schema_version,
        is_synthetic=diagnostic.is_synthetic,
        dataset_id=diagnostic.dataset_id,
    )


def _seed_auth_user(
    account: SeedAccountSpec,
    password: str,
    firebase_app: App,
    report: SeedReport,
    *,
    dry_run: bool,
) -> bool:
    try:
        user = auth.get_user(account.uid, app=firebase_app)
    except auth.UserNotFoundError:
        try:
            existing_by_email = auth.get_user_by_email(account.email, app=firebase_app)
        except auth.UserNotFoundError:
            if not dry_run:
                try:
                    auth.create_user(
                        uid=account.uid,
                        email=account.email,
                        password=password,
                        display_name=account.display_name,
                        email_verified=True,
                        app=firebase_app,
                    )
                except (auth.UidAlreadyExistsError, auth.EmailAlreadyExistsError):
                    report.auth_users.conflicts += 1
                    report.conflict_details.append(
                        f"auth:{account.uid}: creado de forma concurrente con conflicto"
                    )
                    return False
            report.auth_users.created += 1
            return True
        report.auth_users.conflicts += 1
        report.conflict_details.append(
            f"auth:{account.email}: ya existe bajo otro UID ({existing_by_email.uid})"
        )
        return False

    if (user.email or "").lower() != account.email.lower():
        report.auth_users.conflicts += 1
        report.conflict_details.append(
            f"auth:{account.uid}: correo existente distinto al esperado"
        )
        return False
    report.auth_users.existing += 1
    return True


def _seed_profile(
    account: SeedAccountSpec,
    database: Any,
    report: SeedReport,
    *,
    dry_run: bool,
) -> None:
    ref = database.collection("users").document(account.uid)
    snapshot = ref.get()
    if not snapshot.exists:
        if not dry_run:
            try:
                ref.create(account.profile)
            except AlreadyExists:
                report.profiles.conflicts += 1
                report.conflict_details.append(f"users/{account.uid}: conflicto al crear")
                return
        report.profiles.created += 1
        return
    if snapshot.to_dict() == account.profile:
        report.profiles.existing += 1
        return
    report.profiles.conflicts += 1
    report.conflict_details.append(
        f"users/{account.uid}: el perfil existente difiere del conjunto {DATASET_ID}"
    )


def _seed_diagnostic(
    spec: SeedDiagnosticSpec,
    database: Any,
    repository: FirestoreDiagnosticRepository,
    report: SeedReport,
    *,
    dry_run: bool,
) -> None:
    expected = _normalize_diagnostic(spec.diagnostic)
    ref = database.collection("diagnostics").document(expected.id)
    snapshot = ref.get()
    if not snapshot.exists:
        if not dry_run:
            try:
                repository.create(expected)
            except AlreadyExists:
                report.diagnostics.conflicts += 1
                report.conflict_details.append(
                    f"diagnostics/{expected.id}: conflicto al crear"
                )
                return
        report.diagnostics.created += 1
        return
    data = snapshot.to_dict()
    try:
        stored = _normalize_diagnostic(_diagnostic_from_document(expected.id, data))
    except (KeyError, TypeError, ValueError):
        report.diagnostics.conflicts += 1
        report.conflict_details.append(
            f"diagnostics/{expected.id}: estructura existente incompatible con {DATASET_ID}"
        )
        return
    if stored == expected:
        report.diagnostics.existing += 1
        return
    report.diagnostics.conflicts += 1
    report.conflict_details.append(
        f"diagnostics/{expected.id}: el documento existente difiere de {DATASET_ID}"
    )


def apply_seed_plan(
    settings: Settings,
    secrets_config: SeedSecrets,
    *,
    firebase_app: App,
    dry_run: bool = False,
    synthetic_mode: bool = False,
    fixture_path: Path = FIXTURE_PATH,
) -> SeedReport:
    validate_seed_target(settings, synthetic_mode=synthetic_mode)
    plan = build_seed_plan(settings, fixture_path=fixture_path)
    report = SeedReport(
        app_env=settings.app_env,
        firebase_project_id=settings.firebase_project_id,
        dataset_id=DATASET_ID,
        dry_run=dry_run,
        executed_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    )
    database = firestore.client(app=firebase_app, database_id=settings.firestore_database_id)
    repository = FirestoreDiagnosticRepository(
        firebase_app, cursor_signing_key=secrets.token_bytes(32)
    )
    for account in plan:
        auth_ready = _seed_auth_user(
            account,
            secrets_config.for_account(account.key),
            firebase_app,
            report,
            dry_run=dry_run,
        )
        if not auth_ready:
            report.profiles.skipped += 1
            report.diagnostics.skipped += len(account.diagnostics)
            continue
        _seed_profile(account, database, report, dry_run=dry_run)
        for spec in account.diagnostics:
            _seed_diagnostic(spec, database, repository, report, dry_run=dry_run)
    return report


def run_seed(
    *,
    settings: Settings | None = None,
    secrets_config: SeedSecrets | None = None,
    dry_run: bool = False,
    synthetic_mode: bool = False,
    fixture_path: Path = FIXTURE_PATH,
) -> SeedReport:
    resolved_settings = settings or Settings()
    validate_seed_target(resolved_settings, synthetic_mode=synthetic_mode)
    resolved_secrets = secrets_config or SeedSecrets()
    with firebase_runtime(resolved_settings) as firebase_app:
        database = firestore.client(
            app=firebase_app, database_id=resolved_settings.firestore_database_id
        )
        try:
            return apply_seed_plan(
                resolved_settings,
                resolved_secrets,
                firebase_app=firebase_app,
                dry_run=dry_run,
                synthetic_mode=synthetic_mode,
                fixture_path=fixture_path,
            )
        finally:
            database.close()
