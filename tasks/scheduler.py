"""Starts APScheduler in the background so tasks run on their own while the site is up."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from django.conf import settings
from django.db import close_old_connections

logger = logging.getLogger(__name__)

# Keeps the one scheduler for this process (so it can never be started twice).
_scheduler = None


def tick():
    """Look for due tasks and run them. APScheduler calls this every few seconds."""
    from .runner import run_due_tasks

    close_old_connections()
    try:
        ran = run_due_tasks()
        if ran:
            logger.info("Scheduler ran %s task(s).", ran)
    except Exception:  # keep the scheduler alive even if the database is busy
        logger.exception("Scheduler tick failed.")
    finally:
        close_old_connections()


def start():
    """Start the background scheduler once. Does nothing if it is already running."""
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        tick,
        "interval",
        seconds=settings.SCHEDULER_TICK_SECONDS,
        id="check_due_tasks",
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("Task scheduler started (checks every %s seconds).", settings.SCHEDULER_TICK_SECONDS)
    return _scheduler
