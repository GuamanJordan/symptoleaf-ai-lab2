from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.diagnostic_errors import (
    DiagnosticInactive,
    DiagnosticNotFound,
    DiagnosticProfileRequired,
)
from app.repository.diagnostics import InvalidDiagnosticCursor


class Problem(Exception):
    def __init__(self, status: int, title: str, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.title = title
        self.detail = detail


diagnostic_problems = {
    DiagnosticNotFound: (404, "Diagnóstico no encontrado", "El diagnóstico no está disponible."),
    DiagnosticInactive: (409, "Conflicto de estado", "El diagnóstico ya está dado de baja."),
    DiagnosticProfileRequired: (409, "Perfil requerido", "La cuenta aún no tiene un perfil."),
    InvalidDiagnosticCursor: (400, "Cursor inválido", "El cursor no corresponde a la consulta."),
}


async def problem_response(request: Request, exc: Problem) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        media_type="application/problem+json",
        headers={"WWW-Authenticate": "Bearer"} if exc.status == 401 else None,
        content={
            "type": "about:blank",
            "title": exc.title,
            "status": exc.status,
            "detail": exc.detail,
            "instance": request.url.path,
        },
    )


async def validation_problem(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = ", ".join(".".join(map(str, error["loc"])) for error in exc.errors())
    return await problem_response(
        request, Problem(400, "Solicitud inválida", f"Revisa los campos: {fields}.")
    )


async def diagnostic_problem(request: Request, exc: Exception) -> JSONResponse:
    return await problem_response(request, Problem(*diagnostic_problems[type(exc)]))


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(Problem, problem_response)
    app.add_exception_handler(RequestValidationError, validation_problem)
    for error in diagnostic_problems:
        app.add_exception_handler(error, diagnostic_problem)
