from collections.abc import Callable
from typing import Protocol, TypeVar

from app.domain.diagnostic import Diagnostic, DiagnosticPage, DiagnosticStatus

T = TypeVar("T")


class InvalidDiagnosticCursor(ValueError):
    """El cursor no corresponde a la consulta solicitada."""


class DiagnosticRepository(Protocol):
    def create(self, diagnostic: Diagnostic) -> Diagnostic: ...

    def get_owned(
        self, id: str, owner_uid: str, transaction: object | None = None
    ) -> Diagnostic | None: ...

    def list_owned(
        self, owner_uid: str, estado: DiagnosticStatus | None, limit: int, cursor: str | None
    ) -> DiagnosticPage: ...

    def save(self, diagnostic: Diagnostic, transaction: object) -> None: ...

    def run_transaction(self, callback: Callable[[object], T]) -> T: ...
