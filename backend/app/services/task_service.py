from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
import logging
import pytz

from app.models.task import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskStatus, TaskExecution, TaskFrequency
)

logger = logging.getLogger(__name__)

COLLECTION = "tasks"


def _serialize(doc: dict) -> dict:
    """Convert MongoDB document to serializable dict."""
    doc["id"] = str(doc.pop("_id"))
    return doc


def _compute_next_run(schedule) -> datetime:
    """Compute next_run_at in UTC based on schedule."""
    tz = pytz.timezone(schedule.timezone)
    now = datetime.now(tz)

    h, m = map(int, schedule.time.split(":"))

    # Build next run candidate for today in local tz
    candidate = now.replace(hour=h, minute=m, second=0, microsecond=0)

    if schedule.frequency == TaskFrequency.once:
        if candidate <= now:
            candidate += timedelta(days=1)

    elif schedule.frequency == TaskFrequency.daily:
        if candidate <= now:
            candidate += timedelta(days=1)

    elif schedule.frequency == TaskFrequency.weekly:
        days = ["monday", "tuesday", "wednesday", "thursday",
                "friday", "saturday", "sunday"]
        target_day = days.index(schedule.day_of_week) if schedule.day_of_week else 0
        days_ahead = (target_day - now.weekday()) % 7
        if days_ahead == 0 and candidate <= now:
            days_ahead = 7
        candidate = (now + timedelta(days=days_ahead)).replace(
            hour=h, minute=m, second=0, microsecond=0
        )

    elif schedule.frequency == TaskFrequency.monthly:
        target_day = schedule.day_of_month or 1
        try:
            candidate = now.replace(day=target_day, hour=h, minute=m,
                                    second=0, microsecond=0)
            if candidate <= now:
                if now.month == 12:
                    candidate = candidate.replace(year=now.year + 1, month=1)
                else:
                    candidate = candidate.replace(month=now.month + 1)
        except ValueError:
            candidate = now + timedelta(days=30)

    # Convert to UTC, strip tzinfo for MongoDB storage
    return candidate.astimezone(pytz.utc).replace(tzinfo=None)


async def create_task(db: AsyncIOMotorDatabase, payload: TaskCreate) -> TaskResponse:
    now = datetime.utcnow()
    next_run = _compute_next_run(payload.schedule)

    doc = {
        "instruction": payload.instruction,
        "task_name": payload.task_name,
        "task_type": payload.task_type.value,
        "schedule": payload.schedule.model_dump(),
        "parameters": payload.parameters,
        "status": TaskStatus.scheduled.value,
        "notification_channel": payload.notification_channel,
        "timeout_seconds": payload.timeout_seconds,
        "next_run_at": next_run,
        "last_run_at": None,
        "created_at": now,
        "updated_at": now,
        "execution_history": [],
        "is_locked": False,
    }

    result = await db[COLLECTION].insert_one(doc)
    doc["_id"] = result.inserted_id
    return TaskResponse(**_serialize(doc))


async def get_tasks(
    db: AsyncIOMotorDatabase,
    status: Optional[str] = None,
    limit: int = 50
) -> List[TaskResponse]:
    query = {}
    if status:
        query["status"] = status

    cursor = db[COLLECTION].find(query).sort("next_run_at", 1).limit(limit)
    tasks = []
    async for doc in cursor:
        tasks.append(TaskResponse(**_serialize(doc)))
    return tasks


async def get_task(db: AsyncIOMotorDatabase, task_id: str) -> Optional[TaskResponse]:
    try:
        doc = await db[COLLECTION].find_one({"_id": ObjectId(task_id)})
    except Exception:
        return None
    if not doc:
        return None
    return TaskResponse(**_serialize(doc))


async def update_task(
    db: AsyncIOMotorDatabase,
    task_id: str,
    payload: TaskUpdate
) -> Optional[TaskResponse]:
    update_data: Dict[str, Any] = {"updated_at": datetime.utcnow()}

    if payload.task_name:
        update_data["task_name"] = payload.task_name
    if payload.instruction:
        update_data["instruction"] = payload.instruction
    if payload.task_type:
        update_data["task_type"] = payload.task_type.value
    if payload.parameters:
        update_data["parameters"] = payload.parameters
    if payload.timeout_seconds:
        update_data["timeout_seconds"] = payload.timeout_seconds
    if payload.schedule:
        update_data["schedule"] = payload.schedule.model_dump()
        update_data["next_run_at"] = _compute_next_run(payload.schedule)

    try:
        result = await db[COLLECTION].find_one_and_update(
            {"_id": ObjectId(task_id)},
            {"$set": update_data},
            return_document=True
        )
    except Exception:
        return None

    if not result:
        return None
    return TaskResponse(**_serialize(result))


async def delete_task(db: AsyncIOMotorDatabase, task_id: str) -> bool:
    try:
        result = await db[COLLECTION].delete_one({"_id": ObjectId(task_id)})
        return result.deleted_count == 1
    except Exception:
        return False


async def pause_task(db: AsyncIOMotorDatabase, task_id: str) -> Optional[TaskResponse]:
    try:
        result = await db[COLLECTION].find_one_and_update(
            {"_id": ObjectId(task_id)},
            {"$set": {"status": TaskStatus.paused.value, "updated_at": datetime.utcnow()}},
            return_document=True
        )
    except Exception:
        return None
    if not result:
        return None
    return TaskResponse(**_serialize(result))


async def resume_task(db: AsyncIOMotorDatabase, task_id: str) -> Optional[TaskResponse]:
    try:
        doc = await db[COLLECTION].find_one({"_id": ObjectId(task_id)})
        if not doc:
            return None
        from app.models.task import TaskSchedule
        next_run = _compute_next_run(TaskSchedule(**doc["schedule"]))
        result = await db[COLLECTION].find_one_and_update(
            {"_id": ObjectId(task_id)},
            {
                "$set": {
                    "status": TaskStatus.scheduled.value,
                    "is_locked": False,
                    "next_run_at": next_run,
                    "updated_at": datetime.utcnow(),
                }
            },
            return_document=True,
        )
    except Exception:
        return None
    if not result:
        return None
    return TaskResponse(**_serialize(result))


async def trigger_run_now(db: AsyncIOMotorDatabase, task_id: str) -> Optional[TaskResponse]:
    """
    Queue a task for immediate pickup by the scheduler on the next cycle.
    Rejects if the task is already queued or running.
    """
    try:
        doc = await db[COLLECTION].find_one({"_id": ObjectId(task_id)})
        if not doc:
            return None
        if doc.get("status") in (TaskStatus.running.value, TaskStatus.queued.value) or doc.get("is_locked"):
            raise ValueError("Task is already queued or running.")

        now = datetime.utcnow()
        result = await db[COLLECTION].find_one_and_update(
            {"_id": ObjectId(task_id)},
            {
                "$set": {
                    "status": TaskStatus.scheduled.value,
                    "is_locked": False,
                    "next_run_at": now,
                    "updated_at": now,
                }
            },
            return_document=True,
        )
    except ValueError:
        raise
    except Exception:
        return None
    if not result:
        return None
    return TaskResponse(**_serialize(result))


async def recover_stale_queued_tasks(db: AsyncIOMotorDatabase, stale_minutes: int = 30) -> int:
    """
    Missed-task / stuck-lock recovery:
    Unlocks tasks that have been stuck in 'queued' for more than stale_minutes.
    """
    cutoff = datetime.utcnow() - timedelta(minutes=stale_minutes)
    result = await db[COLLECTION].update_many(
        {
            "status": TaskStatus.queued.value,
            "is_locked": True,
            "updated_at": {"$lt": cutoff},
        },
        {
            "$set": {
                "status": TaskStatus.scheduled.value,
                "is_locked": False,
                "updated_at": datetime.utcnow(),
            }
        },
    )
    if result.modified_count:
        logger.warning(f"Recovered {result.modified_count} stale queued task(s).")
    return result.modified_count


async def get_due_tasks(db: AsyncIOMotorDatabase) -> List[dict]:
    """
    Returns tasks that are due and not locked.
    Used by GitHub Actions scheduler.
    """
    now = datetime.utcnow()
    cursor = db[COLLECTION].find({
        "status": TaskStatus.scheduled.value,
        "next_run_at": {"$lte": now},
        "is_locked": False,
    })
    tasks = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        tasks.append(doc)
    return tasks


async def lock_task(db: AsyncIOMotorDatabase, task_id: str) -> bool:
    """
    Atomic lock — prevents duplicate execution.
    Returns True if lock was acquired.
    """
    try:
        result = await db[COLLECTION].find_one_and_update(
            {
                "_id": ObjectId(task_id),
                "is_locked": False,
                "status": TaskStatus.scheduled.value,
            },
            {
                "$set": {
                    "is_locked": True,
                    "status": TaskStatus.queued.value,
                    "updated_at": datetime.utcnow(),
                }
            }
        )
        return result is not None
    except Exception:
        return False


async def get_stats(db: AsyncIOMotorDatabase) -> dict:
    """Dashboard statistics."""
    total      = await db[COLLECTION].count_documents({})
    scheduled  = await db[COLLECTION].count_documents({"status": "scheduled"})
    running    = await db[COLLECTION].count_documents({"status": "running"})
    completed  = await db[COLLECTION].count_documents({"status": "completed"})
    failed     = await db[COLLECTION].count_documents({"status": "failed"})
    paused     = await db[COLLECTION].count_documents({"status": "paused"})

    return {
        "total": total,
        "scheduled": scheduled,
        "running": running,
        "completed": completed,
        "failed": failed,
        "paused": paused,
    }
