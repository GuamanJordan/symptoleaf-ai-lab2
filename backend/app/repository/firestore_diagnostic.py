import hmac
import json
from collections.abc import Callable
from random import uniform
from time import sleep
from typing import Any, cast
from uuid import UUID

from firebase_admin import App, firestore
from google.api_core.exceptions import Aborted
from google.cloud.firestore_v1 import DocumentReference, FieldFilter, Query, Transaction
from google.cloud.firestore_v1.field_path import FieldPath

from app.domain.diagnostic import Diagnostic, DiagnosticPage, DiagnosticStatus
from app.repository.diagnostics import DiagnosticRepository, InvalidDiagnosticCursor


def _mutable_fields(diagnostic: Diagnostic) -> dict[str, Any]:
    return {
        "plant_name": diagnostic.plant_name,
        "disease_name": diagnostic.disease_name,
        "confidence": diagnostic.confidence,
        "treatment": diagnostic.treatment,
        "image_url": diagnostic.image_url,
        "updated_at": diagnostic.updated_at,
        "estado": diagnostic.estado.value,
    }


def _diagnostic_from_document(id: str, data: dict[str, Any]) -> Diagnostic:
    return Diagnostic(
        id=id,
        user_id=data["user_id"],
        plant_name=data["plant_name"],
        disease_name=data["disease_name"],
        confidence=data["confidence"],
        treatment=data.get("treatment"),
        image_url=data.get("image_url"),
        created_at=data["created_at"],
        updated_at=data["updated_at"],
        estado=DiagnosticStatus(data["estado"]),
        schema_version=data["schema_version"],
        is_synthetic=data["is_synthetic"],
        dataset_id=data.get("dataset_id"),
    )


def _cursor_signature(key: bytes, owner_uid: str, estado: DiagnosticStatus | None, id: str) -> str:
    scope = json.dumps((owner_uid, estado, id), separators=(",", ":")).encode("utf-8")
    return hmac.digest(key, scope, "sha256").hex()


def _cursor_anchor(cursor: str, key: bytes, owner_uid: str, estado: DiagnosticStatus | None) -> str:
    if not isinstance(cursor, str) or len(cursor) != 36 + 1 + 64:
        raise InvalidDiagnosticCursor("El cursor de diagnósticos no es válido")
    id, _, signature = cursor.partition(".")
    try:
        if str(UUID(id)) != id.lower():
            raise ValueError
    except ValueError as exc:
        raise InvalidDiagnosticCursor("El UUID de referencia del cursor no es válido") from exc

    expected = _cursor_signature(key, owner_uid, estado, id)
    if not signature.isascii() or not hmac.compare_digest(signature, expected):
        raise InvalidDiagnosticCursor("El cursor no corresponde a la consulta de diagnósticos")
    return id


class FirestoreDiagnosticRepository(DiagnosticRepository):
    def __init__(self, firebase_app: App, *, cursor_signing_key: bytes):
        if len(cursor_signing_key) < 32:
            raise ValueError("La clave para firmar cursores debe tener al menos 32 bytes")
        self._cursor_signing_key = cursor_signing_key
        self._client = firestore.client(app=firebase_app)
        self._diagnostics = self._client.collection("diagnostics")

    def _document(self, id: str) -> DocumentReference:
        if not id or "/" in id:
            raise ValueError("El ID debe ser un segmento de documento de Firestore")
        return self._diagnostics.document(id)

    def create(self, diagnostic: Diagnostic) -> Diagnostic:
        self._document(diagnostic.id).create(
            {
                **_mutable_fields(diagnostic),
                "user_id": diagnostic.user_id,
                "created_at": diagnostic.created_at,
                "schema_version": diagnostic.schema_version,
                "is_synthetic": diagnostic.is_synthetic,
                "dataset_id": diagnostic.dataset_id,
            }
        )
        return diagnostic

    def get_owned(
        self, id: str, owner_uid: str, transaction: object | None = None
    ) -> Diagnostic | None:
        data = self._document(id).get(transaction=cast(Transaction | None, transaction)).to_dict()
        if data is None or data.get("user_id") != owner_uid:
            return None
        return _diagnostic_from_document(id, data)

    def list_owned(
        self,
        owner_uid: str,
        estado: DiagnosticStatus | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> DiagnosticPage:
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("El límite de diagnósticos debe estar entre 1 y 100")
        query = self._diagnostics.where(filter=FieldFilter("user_id", "==", owner_uid))
        if estado is not None:
            estado = DiagnosticStatus(estado)
            query = query.where(filter=FieldFilter("estado", "==", estado.value))
        query = query.order_by("created_at", direction=Query.DESCENDING).order_by(
            FieldPath.document_id(), direction=Query.DESCENDING
        )
        if cursor is not None:
            anchor_id = _cursor_anchor(cursor, self._cursor_signing_key, owner_uid, estado)
            anchor = self._document(anchor_id).get()
            data = anchor.to_dict()
            if data is None or data.get("user_id") != owner_uid or "created_at" not in data:
                raise InvalidDiagnosticCursor(
                    "El cursor no corresponde a la consulta de diagnósticos"
                )
            query = query.start_after(anchor)

        snapshots = query.limit(limit + 1).get()
        items = tuple(
            _diagnostic_from_document(snapshot.id, snapshot.to_dict())
            for snapshot in snapshots[:limit]
        )
        next_cursor = None
        if len(snapshots) > limit:
            id = items[-1].id
            signature = _cursor_signature(self._cursor_signing_key, owner_uid, estado, id)
            next_cursor = f"{id}.{signature}"
        return DiagnosticPage(items=items, next_cursor=next_cursor)

    def save(self, diagnostic: Diagnostic, transaction: object) -> None:
        cast(Transaction, transaction).update(
            self._document(diagnostic.id), _mutable_fields(diagnostic)
        )

    def run_transaction[ResultT](self, callback: Callable[[object], ResultT]) -> ResultT:
        for attempt in range(1, 6):
            try:
                return firestore.transactional(callback)(self._client.transaction(max_attempts=1))
            except (Aborted, ValueError) as exc:
                # El SDK envuelve el ABORTED de commit en ValueError al agotar sus intentos.
                if attempt == 5 or not (
                    isinstance(exc, Aborted) or isinstance(exc.__cause__, Aborted)
                ):
                    raise
                # Cada intento empieza después del rollback del SDK y con un ID nuevo.
                sleep(uniform(0.02, 0.05) * 2 ** (attempt - 1))
        raise AssertionError("El bucle debe devolver un resultado o propagar el último error")
