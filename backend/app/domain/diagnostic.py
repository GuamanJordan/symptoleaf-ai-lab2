from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class DiagnosticStatus(StrEnum):
    ACTIVE = "ACTIVO"
    INACTIVE = "BAJA"


@dataclass(frozen=True, slots=True, kw_only=True)
class Diagnostic:
    id: str
    user_id: str
    plant_name: str
    disease_name: str
    confidence: float
    created_at: datetime
    updated_at: datetime
    treatment: str | None = None
    image_url: str | None = None
    estado: DiagnosticStatus = DiagnosticStatus.ACTIVE
    schema_version: int = 1
    is_synthetic: bool = True
    dataset_id: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DiagnosticPage:
    """Resultados de dominio y cursor devueltos por el repositorio."""

    items: tuple[Diagnostic, ...]
    next_cursor: str | None = None
