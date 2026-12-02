import json
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.config.settings import Settings
from app.domain.diagnostic import DiagnosticStatus
from app.seeds.__main__ import main
from app.seeds.avance1 import (
    DATASET_ID,
    SeedSecrets,
    build_seed_plan,
    deterministic_diagnostic_id,
    deterministic_uid,
    validate_seed_target,
)


def test_fixture_defines_three_synthetic_accounts_and_expected_counts():
    settings = Settings(_env_file=None, app_env="test")
    plan = build_seed_plan(settings)

    assert [account.key for account in plan] == ["A", "B", "C"]
    assert all(account.email.endswith("@example.com") for account in plan)
    assert [len(account.diagnostics) for account in plan] == [3, 3, 0]

    for account in plan:
        assert account.profile["is_synthetic"] is True
        assert account.profile["dataset_id"] == DATASET_ID
        for spec in account.diagnostics:
            diag = spec.diagnostic
            UUID(diag.id)
            assert diag.user_id == account.uid
            assert diag.image_url is None
            assert diag.estado == DiagnosticStatus.ACTIVE
            assert diag.is_synthetic is True
            assert diag.dataset_id == DATASET_ID
            assert diag.schema_version == 1


def test_deterministic_ids_are_reproducible_and_isolated_by_environment():
    uid_local_1 = deterministic_uid("local", "demo-symptoleaf-g3", "A")
    uid_local_2 = deterministic_uid("local", "demo-symptoleaf-g3", "A")
    uid_dev = deterministic_uid("dev", "symptoleaf-g3-dev", "A")
    uid_staging = deterministic_uid("staging", "symptoleaf-g3-staging", "A")
    uid_prod = deterministic_uid("prod", "symptoleaf-g3-prod", "A")

    assert uid_local_1 == uid_local_2
    assert len({uid_local_1, uid_dev, uid_staging, uid_prod}) == 4

    diag_test = deterministic_diagnostic_id("test", "demo-symptoleaf-g3", "a-1")
    diag_dev = deterministic_diagnostic_id("dev", "symptoleaf-g3-dev", "a-1")
    diag_prod = deterministic_diagnostic_id("prod", "symptoleaf-g3-prod", "a-1")
    assert diag_test == deterministic_diagnostic_id("test", "demo-symptoleaf-g3", "a-1")
    assert len({diag_test, diag_dev, diag_prod}) == 3


def test_target_protection_rejects_unregistered_cloud_and_prod_without_synthetic_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="dev", firebase_project_id="symptoleaf-g3-dev")

    registry = tmp_path / "firebase-projects.json"
    registry.write_text(
        json.dumps(
            {
                "dev": "symptoleaf-g3-dev",
                "staging": "symptoleaf-g3-staging",
                "prod": "symptoleaf-g3-prod",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("app.config.settings.REGISTRY_PATH", registry)

    prod_settings = Settings(
        _env_file=None, app_env="prod", firebase_project_id="symptoleaf-g3-prod"
    )
    with pytest.raises(ValueError, match="--synthetic-mode"):
        validate_seed_target(prod_settings, synthetic_mode=False)

    validate_seed_target(prod_settings, synthetic_mode=True)


def test_seed_secrets_require_private_passwords_and_mask_values(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    for key in ("SEED_PASSWORD_A", "SEED_PASSWORD_B", "SEED_PASSWORD_C"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValidationError):
        SeedSecrets(_env_file=None)

    secret_value = "ClavePrivada-Prueba-123!"
    monkeypatch.setenv("SEED_PASSWORD_A", secret_value)
    monkeypatch.setenv("SEED_PASSWORD_B", "ClavePrivada-Prueba-456!")
    monkeypatch.setenv("SEED_PASSWORD_C", "ClavePrivada-Prueba-789!")
    loaded = SeedSecrets(_env_file=None)
    assert secret_value not in repr(loaded)
    assert loaded.for_account("A") == secret_value

    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "symptoleaf-g3-prod")
    assert main(["--dry-run"]) == 1
    captured = capsys.readouterr()
    assert secret_value not in captured.out
    assert secret_value not in captured.err
