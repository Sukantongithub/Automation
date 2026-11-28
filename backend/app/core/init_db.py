"""
MongoDB database initialization.
Creates collections and indexes on startup.
Run once on first start — safe to re-run (indexes are idempotent).
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

logger = logging.getLogger(__name__)


async def init_db(db: AsyncIOMotorDatabase):
    """Create all required indexes."""
    logger.info("Initializing MongoDB indexes...")

    # ── Tasks collection ─────────────────────────────────────
    await db["tasks"].create_index("status")
    await db["tasks"].create_index("next_run_at")
    await db["tasks"].create_index("is_locked")
    await db["tasks"].create_index("created_at")

    # Compound index for the scheduler query (due tasks)
    await db["tasks"].create_index([
        ("status",      1),
        ("next_run_at", 1),
        ("is_locked",   1),
    ], name="scheduler_due_tasks")

    # ── Execution history collection ─────────────────────────
    await db["executions"].create_index("task_id")
    await db["executions"].create_index("status")
    await db["executions"].create_index("started_at")

    # Compound: get history for a task, newest first
    await db["executions"].create_index([
        ("task_id",    1),
        ("started_at", -1),
    ], name="task_execution_history")

    # ── RSS feeds collection ─────────────────────────────────
    await db["rss_feeds"].create_index("is_active")
    await db["rss_feeds"].create_index("summary_frequency")

    logger.info("MongoDB indexes created successfully.")
