from collections.abc import Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from firebase_admin import App, firestore

from app.config.firebase import firebase_runtime
from app.config.settings import Settings, get_settings
from app.controller.diagnostics import router as diagnostics_router
from app.controller.health import router as health_router
from app.exception.problems import install_problem_handlers
from app.repository.firestore_diagnostic import FirestoreDiagnosticRepository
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
            if diagnostic_service_factory is not None:
                application.state.diagnostic_service = diagnostic_service_factory(firebase_app)
                yield
            elif configuration.cursor_signing_key is None:
                application.state.diagnostic_service = None
                yield
            else:
                database = firestore.client(
                    app=firebase_app, database_id=configuration.firestore_database_id
                )
                try:
                    profiles = database.collection("users")
                    repository = FirestoreDiagnosticRepository(
                        firebase_app,
                        cursor_signing_key=configuration.cursor_signing_key.get_secret_value(),
                    )
                    application.state.diagnostic_service = DiagnosticService(
                        repository, lambda uid: profiles.document(uid).get().exists
                    )
                    yield
                finally:
                    database.close()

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
