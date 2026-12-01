import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.domain.diagnostic import Diagnostic, DiagnosticPage, DiagnosticStatus
from app.dto.diagnostic import (
    DiagnosticCreate,
    DiagnosticPageResponse,
    DiagnosticResponse,
    DiagnosticUpdate,
)

FIXTURES_PATH = Path(__file__).with_name("fixtures") / "diagnosticos_avance1.json"
SAMPLES = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
VALID_CREATE = SAMPLES["creacion_valida"]


@pytest.fixture(params=(DiagnosticCreate, DiagnosticUpdate))
def input_dto(request):
    return request.param


def test_valid_create_and_update_payloads():
    assert DiagnosticCreate.model_validate(VALID_CREATE).model_dump() == VALID_CREATE
    update = SAMPLES["actualizacion_valida"]
    assert DiagnosticUpdate.model_validate(update).model_dump() == update


@pytest.mark.parametrize("case", SAMPLES["variantes_validas"], ids=lambda case: case["caso"])
def test_normalizes_supported_inputs(input_dto, case):
    result = input_dto.model_validate(VALID_CREATE | case["cambios"]).model_dump()
    assert {field: result[field] for field in case["esperado"]} == case["esperado"]


@pytest.mark.parametrize("case", SAMPLES["variantes_invalidas"], ids=lambda case: case["caso"])
def test_rejects_invalid_and_protected_inputs(input_dto, case):
    with pytest.raises(ValidationError) as error:
        input_dto.model_validate(VALID_CREATE | case["cambios"])
    assert [item["loc"] for item in error.value.errors()] == [(case["campo"],)]


@pytest.mark.parametrize("field", ["plant_name", "disease_name", "confidence"])
def test_required_fields_cannot_be_omitted_on_create_or_put(input_dto, field):
    data = {key: value for key, value in VALID_CREATE.items() if key != field}
    with pytest.raises(ValidationError) as error:
        input_dto.model_validate(data)
    assert error.value.errors()[0]["loc"] == (field,)
    assert error.value.errors()[0]["type"] == "missing"


def test_omitted_optional_fields_default_to_null(input_dto):
    data = {key: value for key, value in VALID_CREATE.items() if value is not None}
    result = input_dto.model_validate(data)
    assert result.treatment is None
    assert result.image_url is None


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), True, "0.5"])
def test_confidence_must_be_a_finite_number(input_dto, value):
    with pytest.raises(ValidationError, match="confidence"):
        input_dto.model_validate(VALID_CREATE | {"confidence": value})


@pytest.mark.parametrize(
    "value",
    [
        "https:example.com",
        "https://example.com:65536/diagnosis",
        "https://example.com/diagnostic image",
        "\x00https://example.com/diagnosis",
    ],
)
def test_rejects_malformed_image_urls(input_dto, value):
    with pytest.raises(ValidationError, match="image_url"):
        input_dto.model_validate(VALID_CREATE | {"image_url": value})


@pytest.mark.parametrize(
    ("field", "prefix", "max_length"),
    [
        ("plant_name", "", 100),
        ("disease_name", "", 100),
        ("treatment", "", 10_000),
        ("image_url", "https://example.com/", 2_048),
    ],
)
def test_text_limits_are_inclusive(input_dto, field, prefix, max_length):
    maximum = prefix.ljust(max_length, "x")
    result = input_dto.model_validate(VALID_CREATE | {field: maximum})
    assert getattr(result, field) == maximum
    with pytest.raises(ValidationError, match=field):
        input_dto.model_validate(VALID_CREATE | {field: maximum + "x"})


@pytest.fixture
def diagnostic():
    local_zone = timezone(timedelta(hours=-5))
    return Diagnostic(
        id="12345678-1234-4321-8765-123456789abc",
        user_id="uid-sintetico-a",
        created_at=datetime(2026, 12, 1, 8, 0, tzinfo=local_zone),
        updated_at=datetime(2026, 12, 1, 9, 30, tzinfo=local_zone),
        estado=DiagnosticStatus.INACTIVE,
        dataset_id="avance1-v1",
        **VALID_CREATE,
    )


def test_response_serializes_server_fields_and_dates_in_utc(diagnostic):
    payload = DiagnosticResponse.model_validate(diagnostic).model_dump(mode="json")
    assert payload == VALID_CREATE | {
        "id": diagnostic.id,
        "user_id": diagnostic.user_id,
        "created_at": "2026-12-01T13:00:00Z",
        "updated_at": "2026-12-01T14:30:00Z",
        "estado": "BAJA",
        "schema_version": 1,
        "is_synthetic": True,
        "dataset_id": "avance1-v1",
    }
    assert DiagnosticResponse.model_validate(diagnostic).created_at.tzinfo is UTC


def test_response_rejects_naive_timestamps(diagnostic):
    naive = replace(diagnostic, updated_at=diagnostic.updated_at.replace(tzinfo=None))
    with pytest.raises(ValidationError, match="updated_at"):
        DiagnosticResponse.model_validate(naive)


@pytest.mark.parametrize("next_cursor", ["cursor-opaco", None])
def test_page_serializes_diagnostics_and_cursor(diagnostic, next_cursor):
    page = DiagnosticPage(items=(diagnostic,), next_cursor=next_cursor)
    payload = DiagnosticPageResponse.model_validate(page).model_dump(mode="json")
    assert payload == {
        "items": [DiagnosticResponse.model_validate(diagnostic).model_dump(mode="json")],
        "next_cursor": next_cursor,
    }
