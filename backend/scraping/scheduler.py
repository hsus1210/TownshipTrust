"""Scheduler for automated document scraping."""

import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .township_scraper import FlushingTownshipScraper

# Configure logging
logger = logging.getLogger(__name__)

# Global scheduler instance
_scheduler: Optional[AsyncIOScheduler] = None


def get_scheduler() -> AsyncIOScheduler:
    """Get or create the scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


async def scrape_new_documents():
    """Scheduled job to scrape for new documents."""
    logger.info(f"Starting scheduled document scrape at {datetime.now()}")

    try:
        scraper = FlushingTownshipScraper(township_id=1)
        result = scraper.scrape_all(year=datetime.now().year)

        logger.info(
            f"Scrape completed: found={result.documents_found}, "
            f"new={result.documents_new}, status={result.status}"
        )

        if result.documents_new > 0:
            logger.info(f"New files downloaded: {result.downloaded_files}")

            # Trigger processing of new documents
            # The file watcher should pick these up automatically,
            # but we could also trigger processing here if needed
            from ..extraction.data_loader import process_all_pdfs
            from ..scoring.calculator import TrustScoreCalculator

            process_all_pdfs()

            calculator = TrustScoreCalculator(township_id=1)
            calculator.calculate_all()

            logger.info("Processing and scoring completed for new documents")

        if result.errors:
            logger.warning(f"Scrape errors: {result.errors}")

    except Exception as e:
        logger.error(f"Scheduled scrape failed: {e}")


async def reanalyze_high_risk():
    """
    Weekly job to re-analyze high-risk items.

    Constitutional interpretation can evolve with new case law,
    so we periodically re-analyze items flagged as high risk.
    """
    logger.info(f"Starting weekly constitutional re-analysis at {datetime.now()}")

    try:
        from ..constitutional.analyzer import ConstitutionalAnalyzer
        from ..database import get_connection

        conn = get_connection()
        cursor = conn.cursor()

        # Find high-risk analyses older than 30 days
        cursor.execute("""
            SELECT DISTINCT document_type, document_id
            FROM constitutional_analyses
            WHERE risk_level IN ('high', 'critical')
            AND analyzed_at < datetime('now', '-30 days')
        """)

        items = cursor.fetchall()
        conn.close()

        if items:
            logger.info(f"Re-analyzing {len(items)} high-risk items")
            analyzer = ConstitutionalAnalyzer()

            for doc_type, doc_id in items:
                try:
                    if doc_type == "ordinance":
                        await analyzer.analyze_ordinance(doc_id)
                    elif doc_type == "motion":
                        await analyzer.analyze_motion(doc_id)
                except Exception as e:
                    logger.error(f"Failed to re-analyze {doc_type} {doc_id}: {e}")

            logger.info("Re-analysis completed")
        else:
            logger.info("No items need re-analysis")

    except Exception as e:
        logger.error(f"Weekly re-analysis failed: {e}")


def configure_scheduler():
    """Configure scheduled scraping jobs."""
    scheduler = get_scheduler()

    # Daily document scrape at 6 AM local time
    scheduler.add_job(
        scrape_new_documents,
        CronTrigger(hour=6, minute=0),
        id="daily_scrape",
        name="Daily document scrape",
        replace_existing=True
    )

    # Weekly re-analysis on Sundays at 2 AM
    scheduler.add_job(
        reanalyze_high_risk,
        CronTrigger(day_of_week="sun", hour=2, minute=0),
        id="weekly_reanalysis",
        name="Weekly constitutional re-analysis",
        replace_existing=True
    )

    logger.info("Scheduler configured with daily scrape and weekly re-analysis jobs")


def start_scheduler():
    """Start the scheduler."""
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")


def stop_scheduler():
    """Stop the scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown()
        logger.info("Scheduler stopped")


def run_scrape_now(job_type: str = "all", year: int = None) -> dict:
    """
    Run a scrape job immediately (not scheduled).

    Args:
        job_type: Type of scrape ('minutes', 'ordinances', 'all')
        year: Year for minutes scraping

    Returns:
        Dict with job results
    """
    scraper = FlushingTownshipScraper(township_id=1)

    if job_type == "minutes":
        result = scraper.scrape_minutes(year)
    elif job_type == "ordinances":
        result = scraper.scrape_ordinances()
    else:
        result = scraper.scrape_all(year)

    return {
        "job_id": result.job_id,
        "status": result.status,
        "documents_found": result.documents_found,
        "documents_new": result.documents_new,
        "documents_processed": result.documents_processed,
        "errors": result.errors,
        "downloaded_files": result.downloaded_files
    }
