from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import (
    AnyHttpUrl,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StringConstraints,
    TypeAdapter,
    field_validator,
)

from app.domain.diagnostic import DiagnosticStatus

Name = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=100)
]
Confidence = Annotated[FiniteFloat, Field(strict=True, ge=0, le=1)]
Treatment = Annotated[str, StringConstraints(strict=True, max_length=10_000)]
ImageUrl = Annotated[str, Field(strict=True, max_length=2_048, json_schema_extra={"format": "uri"})]

_http_url = TypeAdapter(AnyHttpUrl)


class _DiagnosticFields(BaseModel):
    plant_name: Name
    disease_name: Name
    confidence: Confidence
    treatment: Treatment | None = None
    image_url: ImageUrl | None = None

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if "\\" in value or any(
            character.isspace() or not character.isprintable() for character in value
        ):
            raise ValueError("La URL contiene caracteres no permitidos")
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Se requiere una URL absoluta HTTP o HTTPS")
        _http_url.validate_python(value)
        return value


class DiagnosticCreate(_DiagnosticFields):
    model_config = ConfigDict(extra="forbid")


class DiagnosticUpdate(DiagnosticCreate):
    """Reemplazo de todos los campos editables mediante PUT."""


class DiagnosticResponse(_DiagnosticFields):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: str
    created_at: AwareDatetime
    updated_at: AwareDatetime
    estado: DiagnosticStatus
    schema_version: int
    is_synthetic: bool
    dataset_id: str | None

    @field_validator("created_at", "updated_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)


class DiagnosticPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[DiagnosticResponse]
    next_cursor: str | None
