from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional

from app.core.database import get_db
from app.core.security import verify_api_key
from app.models.execution import (
    ExecutionCreate, ExecutionResultUpdate, ExecutionResponse
)
from app.services import execution_service

router = APIRouter(prefix="/executions", tags=["Executions"], dependencies=[Depends(verify_api_key)])


@router.post("/start", response_model=ExecutionResponse, status_code=201)
async def start_execution(payload: ExecutionCreate, db=Depends(get_db)):
    """
    Called by GitHub Actions after locking a task and submitting Kaggle notebook.
    Creates an execution record and marks task as running.
    """
    return await execution_service.start_execution(db, payload)


@router.post("/complete", response_model=ExecutionResponse)
async def complete_execution(payload: ExecutionResultUpdate, db=Depends(get_db)):
    """
    Called by the Kaggle notebook when it finishes.
    Saves result, logs, updates task status, recalculates next_run_at.
    """
    result = await execution_service.complete_execution(db, payload)
    if not result:
        raise HTTPException(status_code=404, detail="Execution record not found")
    return result


@router.get("/", response_model=List[ExecutionResponse])
async def list_executions(
    status: Optional[str] = Query(None),
    limit:  int           = Query(50, le=200),
    db=Depends(get_db),
):
    """List all recent executions, newest first."""
    return await execution_service.get_all_executions(db, status=status, limit=limit)


@router.get("/stats")
async def execution_stats(db=Depends(get_db)):
    return await execution_service.get_execution_stats(db)


@router.get("/task/{task_id}", response_model=List[ExecutionResponse])
async def task_execution_history(
    task_id: str,
    limit:   int = Query(20, le=100),
    db=Depends(get_db),
):
    """Get execution history for a specific task, newest first."""
    return await execution_service.get_executions_for_task(db, task_id, limit=limit)


@router.get("/{execution_id}", response_model=ExecutionResponse)
async def get_execution(execution_id: str, db=Depends(get_db)):
    exec_rec = await execution_service.get_execution(db, execution_id)
    if not exec_rec:
        raise HTTPException(status_code=404, detail="Execution not found")
    return exec_rec


@router.post("/cleanup")
async def cleanup_executions(
    keep_days: int = Query(30, ge=7, le=365),
    db=Depends(get_db),
):
    """
    Delete execution records older than keep_days.
    Use this to stay within MongoDB Atlas 512 MB free tier.
    """
    deleted = await execution_service.cleanup_old_executions(db, keep_days=keep_days)
    return {"deleted_count": deleted, "kept_days": keep_days}


@router.post("/reconcile-timeouts")
async def reconcile_timeouts(
    grace_seconds: int = Query(300, ge=60, le=3600),
    db=Depends(get_db),
):
    """Mark stale running executions as timed_out and unlock/retry their tasks."""
    timed_out = await execution_service.reconcile_timed_out_executions(db, grace_seconds=grace_seconds)
    return {"timed_out_count": timed_out}
