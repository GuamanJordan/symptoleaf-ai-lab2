from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config.firebase import firebase_runtime
from app.config.settings import Settings, get_settings
from app.controller.health import router as health_router


def create_app(settings: Settings | None = None) -> FastAPI:
    configuration = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        with firebase_runtime(configuration) as firebase_app:
            application.state.firebase_app = firebase_app
            application.state.settings = configuration
            yield

    application = FastAPI(
        title="SymptoLeaf-AI",
        version="0.1.0",
        description="Esqueleto J1/J2. El CRUD de diagnósticos se integrará después de revisión.",
        lifespan=lifespan,
    )
    application.include_router(health_router)
    return application


app = create_app()
