import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.config import get_settings
from bharatiq.core.database import engine, get_db
from bharatiq.core.logging import setup_logging
from bharatiq.modules.analyst.router import router as analyst_router
from bharatiq.modules.analytics.router import router as analytics_router
from bharatiq.modules.auth.router import router as auth_router
from bharatiq.modules.companies.router import router as companies_router
from bharatiq.modules.financials.router import router as financials_router
from bharatiq.modules.ingestion.router import router as ingestion_router
from bharatiq.modules.watchlists.router import router as watchlists_router

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup and shutdown resources."""
    logger.info("Starting %s (%s mode)", settings.app_name, settings.app_env)
    yield
    logger.info("Shutting down %s — closing database pool", settings.app_name)
    await engine.dispose()


def create_app() -> FastAPI:
    """Application factory for BharatIQ."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="AI-powered Indian Financial Intelligence and Learning Platform",
        lifespan=lifespan,
    )

    @app.get("/api/v1/health", tags=["System"])
    async def health_check(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
        """Verify API status and live PostgreSQL connectivity."""
        try:
            await db.execute(text("SELECT 1"))
            return {
                "status": "ok",
                "app": settings.app_name,
                "database": "connected",
            }
        except Exception as exc:
            logger.exception("Database health check failed")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database connection failed",
            ) from exc

    app.include_router(companies_router)
    app.include_router(financials_router)
    app.include_router(analytics_router)
    app.include_router(ingestion_router)
    app.include_router(analyst_router)
    app.include_router(auth_router)
    app.include_router(watchlists_router)

    static_dir = Path(__file__).resolve().parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_dashboard() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    return app


app = create_app()
