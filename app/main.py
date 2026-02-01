"""
Main FastAPI application factory.
Creates and configures the FastAPI application with all routes and middleware.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.api.v1 import api_router, root_router
from app.api.v1.websocket import chat
from app.dependencies import get_prediction_service, get_alert_service

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Background scheduler
scheduler = BackgroundScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown events.
    Handles background scheduler initialization and cleanup.
    """
    # Startup
    logger.info("🚀 Starting Operations Copilot Backend v2.0")
    logger.info(f"📍 Environment: {settings.environment}")
    logger.info(f"📍 Database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'configured'}")
    
    # Initialize services (lazy loading will happen on first use)
    logger.info("✅ Services initialized")
    
    # Start background scheduler
    try:
        prediction_service = get_prediction_service()
        alert_service = get_alert_service()
        
        async def scheduled_predictions():
            """Run predictions and generate alerts"""
            try:
                result = await prediction_service.run_prediction_cycle()
                # Generate alerts from predictions
                alert_service.generate_alerts(
                    result["congestion"]["results"],
                    result["uptime"]["results"]
                )
            except Exception as e:
                logger.error(f"❌ Scheduled prediction error: {e}")
        
        scheduler.add_job(
            scheduled_predictions,
            trigger=IntervalTrigger(minutes=settings.prediction_interval_minutes),
            id='prediction_job',
            name='Run predictions and alerts',
            replace_existing=True
        )
        
        scheduler.start()
        logger.info(f"✅ Scheduler started - predictions every {settings.prediction_interval_minutes} minutes")
    except Exception as e:
        logger.error(f"❌ Scheduler initialization failed: {e}")
    
    logger.info(f"🌐 Server ready on http://{settings.host}:{settings.port}")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Operations Copilot Backend")
    try:
        scheduler.shutdown()
        logger.info("✅ Scheduler stopped")
    except Exception as e:
        logger.error(f"❌ Error stopping scheduler: {e}")


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title="Operations Copilot Backend",
        description="AI-powered battery swap station operations management",
        version="2.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(root_router)  # Health and root endpoints
    app.include_router(api_router)   # API v1 endpoints
    app.include_router(chat.router)  # WebSocket chat
    
    # Mount static files (for web UI)
    try:
        app.mount("/static", StaticFiles(directory="client/web"), name="static")
    except Exception as e:
        logger.warning(f"⚠️ Could not mount static files: {e}")
    
    return app


# Create application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development"
    )
