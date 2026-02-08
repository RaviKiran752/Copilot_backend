"""
FastAPI application initialization and configuration.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.core.scheduler.jobs import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Lifespan context manager for startup and shutdown events.

    Handles:
    - Starting the prediction scheduler
    - Initializing backend components
    - Cleanup on shutdown
    """
    # Startup
    print("🚀 Starting Operations Copilot Backend...")

    # Start the scheduler for periodic predictions
    if settings.enable_scheduler:
        start_scheduler()
        print(f"Scheduler started (interval: {settings.prediction_interval_minutes} minutes)")

    yield

    # Shutdown
    print("🛑 Shutting down Operations Copilot Backend...")
    if settings.enable_scheduler:
        stop_scheduler()
        print("Scheduler stopped")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title="Operations Copilot Backend",
        description="AI-powered battery swap station operations management",
        version="2.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,  # Disable docs in production
        redoc_url="/redoc" if settings.debug else None,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routes
    from src.api.routes import health, stations, predictions, alerts, websocket

    app.include_router(health.router, tags=["Health"])
    app.include_router(stations.router, prefix="/api/v1", tags=["Stations"])
    app.include_router(predictions.router, prefix="/api/v1", tags=["Predictions"])
    app.include_router(alerts.router, prefix="/api/v1", tags=["Alerts"])
    app.include_router(websocket.router, tags=["WebSocket"])

    return app


# Create the app instance
app = create_app()
