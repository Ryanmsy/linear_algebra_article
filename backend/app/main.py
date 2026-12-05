"""Application factory.

Run locally:  uv run uvicorn app.main:create_app --factory --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.repository import ModuleRepository
from app.routes import router as modules_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    app = FastAPI(title="Linear Algebra Kitchen API", version="0.1.0")
    app.state.repository = ModuleRepository.from_directory(settings.data_dir)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_methods=["GET"],
        allow_headers=["*"],
    )
    app.include_router(modules_router)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
