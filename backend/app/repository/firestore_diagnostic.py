import base64
import json
from collections.abc import Callable
from typing import Any, cast

from firebase_admin import App, firestore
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


def _cursor_anchor(cursor: str, owner_uid: str, estado: DiagnosticStatus | None) -> str:
    if not isinstance(cursor, str) or len(cursor) > 1024:
        raise InvalidDiagnosticCursor("El cursor de diagnósticos no es válido")
    try:
        position = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
    except ValueError as exc:
        raise InvalidDiagnosticCursor("El cursor de diagnósticos no es válido") from exc
    if not isinstance(position, list) or len(position) != 3:
        raise InvalidDiagnosticCursor("El cursor de diagnósticos no es válido")
    cursor_uid, cursor_estado, id = position
    if cursor_uid != owner_uid or cursor_estado != estado:
        raise InvalidDiagnosticCursor("El cursor no corresponde a la consulta de diagnósticos")
    if not isinstance(id, str) or not id or "/" in id:
        raise InvalidDiagnosticCursor("El cursor de diagnósticos no es válido")
    return id


class FirestoreDiagnosticRepository(DiagnosticRepository):
    def __init__(self, firebase_app: App):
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
            anchor = self._document(_cursor_anchor(cursor, owner_uid, estado)).get()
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
            position = json.dumps((owner_uid, estado, items[-1].id), ensure_ascii=False)
            next_cursor = base64.urlsafe_b64encode(position.encode("utf-8")).decode("ascii")
        return DiagnosticPage(items=items, next_cursor=next_cursor)

    def save(self, diagnostic: Diagnostic, transaction: object) -> None:
        cast(Transaction, transaction).update(
            self._document(diagnostic.id), _mutable_fields(diagnostic)
        )

    def run_transaction[ResultT](self, callback: Callable[[object], ResultT]) -> ResultT:
        return firestore.transactional(callback)(self._client.transaction())
