from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.responses import success_response
from app.routers import auth, dashboard, projects, tasks


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Lightweight Jira/Trello-inspired Project Management Platform built with FastAPI, "
            "SQLAlchemy, Alembic, JWT authentication, and centralized Policy-Based Access Control (PBAC)."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"https://([a-zA-Z0-9-]+\.)*vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(tasks.router)
    app.include_router(dashboard.router)

    @app.get("/api/health", tags=["Health"], summary="Health check endpoint")
    def health_check():
        return success_response(
            data={"status": "healthy", "environment": settings.ENVIRONMENT},
            message="Service is healthy",
        )

    return app


app = create_app()
