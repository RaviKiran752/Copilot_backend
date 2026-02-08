"""
Background scheduler jobs for periodic tasks.
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.config import settings

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = BackgroundScheduler()


def run_predictions():
    """
    Run prediction cycle for all stations and devices.

    This job runs periodically to:
    - Generate congestion predictions
    - Generate uptime predictions
    - Create alerts based on thresholds
    - Broadcast alerts to connected clients
    """
    try:
        from src.api.dependencies import backend_service

        logger.info("Running scheduled prediction cycle...")

        # Run congestion predictions
        congestion_results = backend_service.congestion_agent.run()
        logger.info(f"Generated {len(congestion_results)} congestion predictions")

        # Run uptime predictions
        uptime_results = backend_service.uptime_agent.run()
        logger.info(f"Generated {len(uptime_results)} uptime predictions")





        logger.info("Prediction cycle complete")

    except Exception as e:
        logger.error(f"Prediction cycle failed: {e}")


def start_scheduler():
    """Start the background scheduler."""
    try:
        # Add prediction job
        scheduler.add_job(
            run_predictions,
            trigger=IntervalTrigger(minutes=settings.prediction_interval_minutes),
            id="prediction_cycle",
            name="Periodic Prediction Cycle",
            replace_existing=True
        )

        scheduler.start()
        logger.info(f"Scheduler started (interval: {settings.prediction_interval_minutes} minutes)")

    except Exception as e:
        logger.error(f"Scheduler start failed: {e}")


def stop_scheduler():
    """Stop the background scheduler."""
    try:
        scheduler.shutdown()
        logger.info("Scheduler stopped")
    except Exception as e:
        logger.error(f"Scheduler stop failed: {e}")
