from time import time
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth

from app.domain.diagnostic import DiagnosticStatus
from app.dto.diagnostic import (
    DiagnosticCreate,
    DiagnosticPageResponse,
    DiagnosticResponse,
    DiagnosticUpdate,
)
from app.exception.problems import Problem
from app.service.diagnostics import DiagnosticService

bearer = HTTPBearer(auto_error=False)

def problem_doc(description: str) -> dict:
    return {
        "description": description,
        "content": {"application/problem+json": {"schema": {
            "type": "object",
            "required": ["type", "title", "status", "detail", "instance"],
            "properties": {
                key: {"type": "integer" if key == "status" else "string"}
                for key in ("type", "title", "status", "detail", "instance")
            },
        }}},
    }


router = APIRouter(
    prefix="/api/diagnosticos",
    tags=["Diagnósticos"],
    responses={
        400: problem_doc("Solicitud inválida"),
        401: problem_doc("Token ausente o inválido"),
        503: problem_doc("Servicio no disponible"),
        "4XX": problem_doc("Error del cliente"),
    },
)


def firebase_uid(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    invalid = Problem(401, "Autenticación requerida", "Envía un token válido de Firebase.")
    if credentials is None:
        raise invalid
    try:
        claims = auth.verify_id_token(credentials.credentials, app=request.app.state.firebase_app)
    except auth.CertificateFetchError as exc:
        raise Problem(503, "Autenticación no disponible", "Intenta nuevamente.") from exc
    except (ValueError, auth.InvalidIdTokenError) as exc:
        raise invalid from exc
    uid = claims.get("uid")
    # Firebase Admin omite la comprobación de expiración con Auth Emulator.
    expires_at = claims.get("exp")
    if not isinstance(uid, str) or not uid or type(expires_at) is not int or expires_at <= time():
        raise invalid
    return uid


def get_diagnostic_service(request: Request) -> DiagnosticService:
    service = request.app.state.diagnostic_service
    if service is None:
        raise Problem(503, "Diagnósticos no disponibles", "Falta configurar la firma del cursor.")
    return service


Uid = Annotated[str, Depends(firebase_uid)]
Service = Annotated[DiagnosticService, Depends(get_diagnostic_service)]


@router.post(
    "", status_code=201, response_model=DiagnosticResponse,
    responses={
        201: {"headers": {"Location": {"schema": {"type": "string"}}}},
        409: problem_doc("La cuenta no tiene perfil"),
    },
)
def create(data: DiagnosticCreate, response: Response, uid: Uid, service: Service):
    created = service.create(uid, data)
    response.headers["Location"] = f"/api/diagnosticos/{created.id}"
    return created


@router.get("", response_model=DiagnosticPageResponse)
def list_diagnostics(
    uid: Uid,
    service: Service,
    estado: Annotated[
        DiagnosticStatus | Literal["TODOS"],
        Query(description="ACTIVO por defecto, BAJA o TODOS para consultar ambos estados."),
    ] = DiagnosticStatus.ACTIVE,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(min_length=1)] = None,
):
    return service.list(uid, None if estado == "TODOS" else estado, limit, cursor)


@router.get(
    "/{diagnostic_id}", response_model=DiagnosticResponse,
    responses={404: problem_doc("Diagnóstico no encontrado")},
)
def detail(diagnostic_id: UUID, uid: Uid, service: Service):
    return service.get(uid, str(diagnostic_id))


@router.put(
    "/{diagnostic_id}", response_model=DiagnosticResponse,
    responses={
        404: problem_doc("Diagnóstico no encontrado"),
        409: problem_doc("Diagnóstico dado de baja"),
    },
)
def update(diagnostic_id: UUID, data: DiagnosticUpdate, uid: Uid, service: Service):
    return service.update(uid, str(diagnostic_id), data)


@router.patch(
    "/{diagnostic_id}/baja", response_model=DiagnosticResponse,
    responses={
        404: problem_doc("Diagnóstico no encontrado"),
        409: problem_doc("Diagnóstico dado de baja"),
    },
)
def deactivate(diagnostic_id: UUID, uid: Uid, service: Service):
    return service.deactivate(uid, str(diagnostic_id))
