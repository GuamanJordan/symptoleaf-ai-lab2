from fastapi import APIRouter

router = APIRouter(tags=["infraestructura"])


@router.get("/health", summary="Disponibilidad del proceso, no prueba de la base de datos")
def health() -> dict[str, str]:
    return {"status": "ok"}
