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


@pytest.mark.parametrize("collision", ["uid", "email"])
def test_auth_conflict_skips_dependent_documents(seed_env, collision, request):
    settings, firebase_app, db, plan = seed_env
    account, other, empty = plan
    uid = account.uid if collision == "uid" else f"{account.uid}-other"
    email = "seed-conflict@example.com" if collision == "uid" else account.email
    auth.create_user(uid=uid, email=email, app=firebase_app)
    if collision == "email":
        request.addfinalizer(lambda: auth.delete_user(uid, app=firebase_app))

    profile = db.collection("users").document(account.uid)
    existing_profile = {"email": "preserve-profile@example.com"}
    if collision == "email":
        profile.create(existing_profile)
    diagnostics = [
        db.collection("diagnostics").document(spec.diagnostic.id)
        for spec in account.diagnostics
    ]
    existing_diagnostic = {"user_id": account.uid, "plant_name": "Conservar"}
    diagnostics[0].create(existing_diagnostic)

    for dry_run in (True, False):
        report = apply_seed_plan(
            settings, _test_secrets(), firebase_app=firebase_app, dry_run=dry_run
        )

        assert report.auth_users.conflicts == 1
        assert report.auth_users.created == 2
        assert len(report.conflict_details) == 1
        assert report.profiles.skipped == 1
        assert report.profiles.created == 2
        assert report.diagnostics.skipped == 3
        assert report.diagnostics.created == 3
        assert profile.get().to_dict() == (existing_profile if collision == "email" else None)
        assert [ref.get().to_dict() for ref in diagnostics] == [existing_diagnostic, None, None]
        assert auth.get_user(uid, app=firebase_app).email == email
        assert db.collection("users").document(other.uid).get().exists is (not dry_run)
        assert db.collection("users").document(empty.uid).get().exists is (not dry_run)
        for spec in other.diagnostics:
            ref = db.collection("diagnostics").document(spec.diagnostic.id)
            assert ref.get().exists is (not dry_run)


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
