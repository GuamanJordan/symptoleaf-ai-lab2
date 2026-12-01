from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from app.domain.diagnostic import Diagnostic, DiagnosticPage, DiagnosticStatus
from app.domain.diagnostic_errors import (
    DiagnosticInactive,
    DiagnosticNotFound,
    DiagnosticProfileRequired,
)
from app.dto.diagnostic import DiagnosticCreate, DiagnosticUpdate
from app.repository.diagnostics import DiagnosticRepository


class DiagnosticService:
    def __init__(
        self, repository: DiagnosticRepository, profile_exists: Callable[[str], bool]
    ) -> None:
        self.repository = repository
        self.profile_exists = profile_exists

    def create(self, uid: str, data: DiagnosticCreate) -> Diagnostic:
        if not self.profile_exists(uid):
            raise DiagnosticProfileRequired()
        now = datetime.now(UTC)
        return self.repository.create(
            Diagnostic(
                id=str(uuid4()), user_id=uid, created_at=now, updated_at=now, **data.model_dump()
            )
        )

    def list(
        self, uid: str, estado: DiagnosticStatus | None, limit: int, cursor: str | None
    ) -> DiagnosticPage:
        return self.repository.list_owned(uid, estado, limit, cursor)

    def get(self, uid: str, diagnostic_id: str) -> Diagnostic:
        return self._get_owned(uid, diagnostic_id)

    def update(self, uid: str, diagnostic_id: str, data: DiagnosticUpdate) -> Diagnostic:
        return self._change(
            uid, diagnostic_id,
            lambda current: replace(current, updated_at=datetime.now(UTC), **data.model_dump()),
        )

    def deactivate(self, uid: str, diagnostic_id: str) -> Diagnostic:
        return self._change(
            uid, diagnostic_id,
            lambda current: replace(
                current, estado=DiagnosticStatus.INACTIVE, updated_at=datetime.now(UTC)
            ),
        )

    def _get_owned(
        self, uid: str, diagnostic_id: str, transaction: object | None = None
    ) -> Diagnostic:
        diagnostic = self.repository.get_owned(diagnostic_id, uid, transaction)
        if diagnostic is None or diagnostic.user_id != uid:
            raise DiagnosticNotFound()
        return diagnostic

    def _change(
        self, uid: str, diagnostic_id: str, change: Callable[[Diagnostic], Diagnostic]
    ) -> Diagnostic:
        def mutate(transaction: object) -> Diagnostic:
            current = self._get_owned(uid, diagnostic_id, transaction)
            if current.estado == DiagnosticStatus.INACTIVE:
                raise DiagnosticInactive()
            changed = change(current)
            self.repository.save(changed, transaction)
            return changed

        return self.repository.run_transaction(mutate)
