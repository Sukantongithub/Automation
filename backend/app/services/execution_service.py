"""
Execution history service.
Manages individual task run records in the 'executions' collection.
Separate from the tasks collection for clean history tracking.
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime, timezone
from typing import List, Optional
import logging
import uuid

from app.models.execution import (
    ExecutionCreate, ExecutionResultUpdate,
    ExecutionResponse, ExecutionStatus
)
from app.models.task import TaskStatus
from app.services import notification_service

logger = logging.getLogger(__name__)

EXEC_COL = "executions"
TASK_COL = "tasks"


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


async def start_execution(
    db: AsyncIOMotorDatabase,
    payload: ExecutionCreate,
) -> ExecutionResponse:
    """
    Called by GitHub Actions after it locks the task and submits Kaggle notebook.
    Creates an execution record and marks the task as 'queued'.
    """
    now = datetime.utcnow()

    # Get task name for denormalization
    task_doc = await db[TASK_COL].find_one({"_id": ObjectId(payload.task_id)})
    task_name = task_doc["task_name"] if task_doc else "Unknown Task"

    exec_doc = {
        "task_id":            payload.task_id,
        "task_name":          task_name,
        "status":             ExecutionStatus.running.value,
        "kaggle_notebook_id": payload.kaggle_notebook_id,
        "started_at":         now,
        "completed_at":       None,
        "duration_seconds":   None,
        "result":             None,
        "logs":               [],
        "error_message":      None,
        "retry_count":        0,
    }

    result = await db[EXEC_COL].insert_one(exec_doc)
    exec_doc["_id"] = result.inserted_id

    # Update task status to running
    await db[TASK_COL].update_one(
        {"_id": ObjectId(payload.task_id)},
        {
            "$set": {
                "status":     TaskStatus.running.value,
                "updated_at": now,
            }
        }
    )

    await notification_service.notify_task_started(
        task_name=task_name,
        task_id=payload.task_id,
        execution_id=str(exec_doc["_id"]),
    )

    return ExecutionResponse(**_serialize(exec_doc))


async def complete_execution(
    db: AsyncIOMotorDatabase,
    payload: ExecutionResultUpdate,
) -> Optional[ExecutionResponse]:
    """
    Called by the Kaggle notebook when it finishes.
    Updates execution record and task status, recalculates next_run_at.
    """
    now = payload.completed_at or datetime.utcnow()

    # Get the execution record to calculate duration
    exec_doc = await db[EXEC_COL].find_one({"_id": ObjectId(payload.execution_id)})
    if not exec_doc:
        logger.error(f"Execution {payload.execution_id} not found")
        return None

    duration = (now - exec_doc["started_at"]).total_seconds() if exec_doc.get("started_at") else None

    # Update execution record
    update = {
        "status":           payload.status.value,
        "result":           payload.result,
        "logs":             payload.logs,
        "completed_at":     now,
        "duration_seconds": duration,
        "error_message":    payload.error_message,
    }

    updated_exec = await db[EXEC_COL].find_one_and_update(
        {"_id": ObjectId(payload.execution_id)},
        {"$set": update},
        return_document=True,
    )
    if not updated_exec:
        return None

    # Map execution status → task status, with safe retry handling
    from app.core.config import settings
    from datetime import timedelta

    task_doc = await db[TASK_COL].find_one({"_id": ObjectId(payload.task_id)})
    current_retries = int(task_doc.get("retry_count", 0)) if task_doc else 0
    next_run = None

    if payload.status == ExecutionStatus.completed:
        new_task_status = TaskStatus.scheduled
        new_retry_count = 0
        if task_doc:
            from app.services.task_service import _compute_next_run
            from app.models.task import TaskSchedule
            import pytz  # noqa — ensure pytz available
            try:
                schedule = TaskSchedule(**task_doc["schedule"])
                next_run = _compute_next_run(schedule)
            except Exception as e:
                logger.error(f"Failed to compute next_run_at: {e}")
    elif payload.status in (ExecutionStatus.failed, ExecutionStatus.timed_out) and current_retries < settings.MAX_RETRIES:
        new_task_status = TaskStatus.scheduled
        new_retry_count = current_retries + 1
        next_run = now + timedelta(minutes=15)
        logger.warning(
            f"Task {payload.task_id} {payload.status.value}; scheduling retry "
            f"{new_retry_count}/{settings.MAX_RETRIES} at {next_run} UTC."
        )
    elif payload.status == ExecutionStatus.needs_approval:
        new_task_status = TaskStatus.needs_approval
        new_retry_count = current_retries
    else:
        new_task_status = TaskStatus.timed_out if payload.status == ExecutionStatus.timed_out else TaskStatus.failed
        new_retry_count = current_retries

    task_update = {
        "status":      new_task_status.value,
        "last_run_at": now,
        "is_locked":   False,
        "retry_count": new_retry_count,
        "updated_at":  now,
    }
    if next_run:
        task_update["next_run_at"] = next_run

    await db[TASK_COL].update_one(
        {"_id": ObjectId(payload.task_id)},
        {"$set": task_update}
    )

    logger.info(
        f"Execution {payload.execution_id} completed with status={payload.status}. "
        f"Task {payload.task_id} → {new_task_status}. Next run: {next_run}"
    )

    task_name = updated_exec.get("task_name", "Task")
    if payload.status == ExecutionStatus.completed:
        await notification_service.notify_task_completed(task_name, duration, payload.result)
    elif payload.status == ExecutionStatus.timed_out:
        await notification_service.notify_task_timed_out(task_name, duration)
    elif payload.status == ExecutionStatus.needs_approval:
        await notification_service.notify_task_needs_approval(task_name, payload.error_message)
    else:
        await notification_service.notify_task_failed(task_name, payload.error_message)

    return ExecutionResponse(**_serialize(updated_exec))


async def get_executions_for_task(
    db: AsyncIOMotorDatabase,
    task_id: str,
    limit: int = 20,
) -> List[ExecutionResponse]:
    """Get execution history for a specific task, newest first."""
    cursor = (
        db[EXEC_COL]
        .find({"task_id": task_id})
        .sort("started_at", -1)
        .limit(limit)
    )
    results = []
    async for doc in cursor:
        results.append(ExecutionResponse(**_serialize(doc)))
    return results


async def get_all_executions(
    db: AsyncIOMotorDatabase,
    status: Optional[str] = None,
    limit: int = 50,
) -> List[ExecutionResponse]:
    """Get all recent executions, optionally filtered by status."""
    query = {}
    if status:
        query["status"] = status

    cursor = (
        db[EXEC_COL]
        .find(query)
        .sort("started_at", -1)
        .limit(limit)
    )
    results = []
    async for doc in cursor:
        results.append(ExecutionResponse(**_serialize(doc)))
    return results


async def get_execution(
    db: AsyncIOMotorDatabase,
    execution_id: str,
) -> Optional[ExecutionResponse]:
    try:
        doc = await db[EXEC_COL].find_one({"_id": ObjectId(execution_id)})
    except Exception:
        return None
    if not doc:
        return None
    return ExecutionResponse(**_serialize(doc))


async def get_execution_stats(db: AsyncIOMotorDatabase) -> dict:
    """Aggregate execution statistics."""
    total      = await db[EXEC_COL].count_documents({})
    completed  = await db[EXEC_COL].count_documents({"status": "completed"})
    failed     = await db[EXEC_COL].count_documents({"status": "failed"})
    running    = await db[EXEC_COL].count_documents({"status": "running"})
    timed_out  = await db[EXEC_COL].count_documents({"status": "timed_out"})

    # Average duration of completed executions
    pipeline = [
        {"$match": {"status": "completed", "duration_seconds": {"$ne": None}}},
        {"$group": {"_id": None, "avg_duration": {"$avg": "$duration_seconds"}}},
    ]
    avg_result = await db[EXEC_COL].aggregate(pipeline).to_list(1)
    avg_duration = round(avg_result[0]["avg_duration"], 1) if avg_result else None

    return {
        "total":        total,
        "completed":    completed,
        "failed":       failed,
        "running":      running,
        "timed_out":    timed_out,
        "avg_duration_seconds": avg_duration,
    }


async def cleanup_old_executions(
    db: AsyncIOMotorDatabase,
    keep_days: int = 30,
) -> int:
    """
    Delete execution records older than keep_days.
    Call this monthly to stay within MongoDB Atlas 512 MB free tier.
    """
    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(days=keep_days)
    result = await db[EXEC_COL].delete_many({"started_at": {"$lt": cutoff}})
    logger.info(f"Cleaned up {result.deleted_count} executions older than {keep_days} days.")
    return result.deleted_count


async def reconcile_timed_out_executions(
    db: AsyncIOMotorDatabase,
    grace_seconds: int = 300,
) -> int:
    """
    Detect executions stuck in 'running' past their task's timeout_seconds + grace_seconds
    and mark them as timed_out.
    """
    from datetime import timedelta
    now = datetime.utcnow()
    cursor = db[EXEC_COL].find({"status": ExecutionStatus.running.value})
    timed_out_count = 0

    async for exec_doc in cursor:
        task_doc = await db[TASK_COL].find_one({"_id": ObjectId(exec_doc["task_id"])})
        max_seconds = int(task_doc.get("timeout_seconds", 3600)) if task_doc else 3600
        started_at = exec_doc.get("started_at")
        if started_at and now > started_at + timedelta(seconds=max_seconds + grace_seconds):
            await complete_execution(
                db,
                ExecutionResultUpdate(
                    execution_id=str(exec_doc["_id"]),
                    task_id=exec_doc["task_id"],
                    status=ExecutionStatus.timed_out,
                    logs=exec_doc.get("logs", []) + [
                        f"[Reconciler] Execution exceeded {max_seconds}s + {grace_seconds}s grace period."
                    ],
                    completed_at=now,
                    error_message="Execution timed out (reconciled by scheduler).",
                ),
            )
            timed_out_count += 1

    return timed_out_count
