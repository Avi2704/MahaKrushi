"""
APScheduler background jobs for real-time data refresh.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from services.weather_service import refresh_all_districts
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def weather_refresh_job():
    logger.info("Running weather refresh job...")
    try:
        await refresh_all_districts()
        logger.info("Weather refresh complete.")
    except Exception as e:
        logger.error(f"Weather refresh failed: {e}")

async def mandi_refresh_job():
    logger.info("Running mandi price refresh job...")
    # Invalidate mandi cache to force re-fetch on next request
    from services.mandi_service import _mandi_cache
    _mandi_cache.clear()
    logger.info("Mandi cache cleared.")

def start_scheduler():
    scheduler.add_job(weather_refresh_job, IntervalTrigger(minutes=15), id="weather_refresh", replace_existing=True)
    scheduler.add_job(mandi_refresh_job, IntervalTrigger(minutes=30), id="mandi_refresh", replace_existing=True)
    scheduler.start()
    logger.info("APScheduler started: weather 15min, mandi 30min")

def stop_scheduler():
    scheduler.shutdown()
