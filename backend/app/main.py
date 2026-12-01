from collections.abc import Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from firebase_admin import App

from app.config.firebase import firebase_runtime
from app.config.settings import Settings, get_settings
from app.controller.diagnostics import router as diagnostics_router
from app.controller.health import router as health_router
from app.exception.problems import install_problem_handlers
from app.service.diagnostics import DiagnosticService


def create_app(
    settings: Settings | None = None,
    *,
    diagnostic_service_factory: Callable[[App], DiagnosticService] | None = None,
) -> FastAPI:
    configuration = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        with firebase_runtime(configuration) as firebase_app:
            application.state.firebase_app = firebase_app
            application.state.settings = configuration
            application.state.diagnostic_service = (
                diagnostic_service_factory(firebase_app) if diagnostic_service_factory else None
            )
            yield

    application = FastAPI(
        title="SymptoLeaf-AI",
        version="0.1.0",
        description="API de diagnósticos de SymptoLeaf-AI.",
        lifespan=lifespan,
    )
    application.include_router(health_router)
    application.include_router(diagnostics_router)
    install_problem_handlers(application)
    return application


app = create_app()
