from datetime import UTC, datetime

import pytest
from firebase_admin import auth, firestore
from google.cloud.firestore_v1 import FieldFilter
from pydantic import SecretStr

from app.config.firebase import firebase_runtime
from app.config.settings import Settings
from app.seeds.__main__ import main
from app.seeds.avance1 import SeedSecrets, apply_seed_plan, build_seed_plan

pytestmark = pytest.mark.emulator


def _test_secrets() -> SeedSecrets:
    return SeedSecrets(
        _env_file=None,
        seed_password_a=SecretStr("Emulador-Semilla-A-2026!"),
        seed_password_b=SecretStr("Emulador-Semilla-B-2026!"),
        seed_password_c=SecretStr("Emulador-Semilla-C-2026!"),
    )


@pytest.fixture
def seed_env():
    settings = Settings(_env_file=None, app_env="test")
    plan = build_seed_plan(settings)
    with firebase_runtime(settings) as firebase_app:
        db = firestore.client(app=firebase_app)

        def cleanup() -> None:
            for account in plan:
                for spec in account.diagnostics:
                    db.collection("diagnostics").document(spec.diagnostic.id).delete()
                db.collection("users").document(account.uid).delete()
                try:
                    auth.delete_user(account.uid, app=firebase_app)
                except auth.UserNotFoundError:
                    pass

        cleanup()
        try:
            yield settings, firebase_app, db, plan
        finally:
            cleanup()
            db.close()


def test_dry_run_idempotency_resumption_and_conflict_protection(seed_env):
    settings, firebase_app, db, plan = seed_env
    secrets_cfg = _test_secrets()

    dry = apply_seed_plan(settings, secrets_cfg, firebase_app=firebase_app, dry_run=True)
    assert dry.dry_run is True
    assert dry.auth_users.created == 3 and dry.profiles.created == 3
    assert dry.diagnostics.created == 6
    assert db.collection("users").document(plan[0].uid).get().exists is False
    with pytest.raises(auth.UserNotFoundError):
        auth.get_user(plan[0].uid, app=firebase_app)

    first = apply_seed_plan(settings, secrets_cfg, firebase_app=firebase_app, dry_run=False)
    assert first.auth_users.created == 3 and first.auth_users.conflicts == 0
    assert first.profiles.created == 3 and first.profiles.conflicts == 0
    assert first.diagnostics.created == 6 and first.diagnostics.conflicts == 0
    assert (
        len(
            list(
                db.collection("diagnostics")
                .where(filter=FieldFilter("user_id", "==", plan[2].uid))
                .stream()
            )
        )
        == 0
    )

    second = apply_seed_plan(settings, secrets_cfg, firebase_app=firebase_app, dry_run=False)
    assert second.auth_users.created == 0 and second.auth_users.existing == 3
    assert second.profiles.created == 0 and second.profiles.existing == 3
    assert second.diagnostics.created == 0 and second.diagnostics.existing == 6
    assert second.conflict_details == []

    # Simular interrupción eliminando el perfil de B y un diagnóstico de A.
    missing_diag_id = plan[0].diagnostics[1].diagnostic.id
    db.collection("users").document(plan[1].uid).delete()
    db.collection("diagnostics").document(missing_diag_id).delete()

    resumed = apply_seed_plan(settings, secrets_cfg, firebase_app=firebase_app, dry_run=False)
    assert resumed.auth_users.created == 0 and resumed.auth_users.existing == 3
    assert resumed.profiles.created == 1 and resumed.profiles.existing == 2
    assert resumed.diagnostics.created == 1 and resumed.diagnostics.existing == 5
    assert db.collection("users").document(plan[1].uid).get().exists is True
    assert db.collection("diagnostics").document(missing_diag_id).get().exists is True

    # Simular discrepancia en un documento existente: no debe sobrescribirse.
    modified_diag_id = plan[0].diagnostics[0].diagnostic.id
    db.collection("diagnostics").document(modified_diag_id).update(
        {"plant_name": "Tomate modificado", "updated_at": datetime.now(UTC)}
    )
    conflict = apply_seed_plan(settings, secrets_cfg, firebase_app=firebase_app, dry_run=False)
    assert conflict.diagnostics.conflicts == 1
    assert conflict.diagnostics.existing == 5
    assert conflict.diagnostics.created == 0
    assert len(conflict.conflict_details) == 1
    assert (
        db.collection("diagnostics").document(modified_diag_id).get().to_dict()["plant_name"]
        == "Tomate modificado"
    )


def test_cli_outputs_summary_without_secrets(
    seed_env, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    secrets_cfg = _test_secrets()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "demo-symptoleaf-g3")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-symptoleaf-g3")
    monkeypatch.setenv("SEED_PASSWORD_A", secrets_cfg.for_account("A"))
    monkeypatch.setenv("SEED_PASSWORD_B", secrets_cfg.for_account("B"))
    monkeypatch.setenv("SEED_PASSWORD_C", secrets_cfg.for_account("C"))

    exit_code = main(["--dry-run"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert secrets_cfg.for_account("A") not in captured.out
    assert secrets_cfg.for_account("B") not in captured.out
    assert secrets_cfg.for_account("C") not in captured.out
    assert '"dataset_id": "avance1-v1"' in captured.out
