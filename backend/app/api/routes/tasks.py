from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional

from app.core.database import get_db
from app.models.task import (
    TaskCreate, TaskUpdate, TaskResponse, ParsedInstruction
)
from app.services import task_service
from app.parsers.instruction_parser import parse_instruction

router = APIRouter(prefix="/tasks", tags=["Tasks"])


# ----------------------------------------------------------------
# PARSE — deterministic, no AI
# ----------------------------------------------------------------
@router.post("/parse", response_model=ParsedInstruction)
async def parse_task_instruction(body: dict):
    """
    Parse a natural-language instruction deterministically.
    Returns suggested schedule and task type.
    No AI model is used here.
    """
    instruction = body.get("instruction", "").strip()
    if not instruction:
        raise HTTPException(status_code=400, detail="instruction is required")
    return parse_instruction(instruction)


# ----------------------------------------------------------------
# CREATE
# ----------------------------------------------------------------
@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(payload: TaskCreate, db=Depends(get_db)):
    return await task_service.create_task(db, payload)


# ----------------------------------------------------------------
# LIST
# ----------------------------------------------------------------
@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    db=Depends(get_db),
):
    return await task_service.get_tasks(db, status=status, limit=limit)


# ----------------------------------------------------------------
# STATS
# ----------------------------------------------------------------
@router.get("/stats")
async def get_stats(db=Depends(get_db)):
    return await task_service.get_stats(db)


# ----------------------------------------------------------------
# DUE TASKS — used by GitHub Actions
# ----------------------------------------------------------------
@router.get("/due")
async def get_due_tasks(db=Depends(get_db)):
    return await task_service.get_due_tasks(db)


# ----------------------------------------------------------------
# GET ONE
# ----------------------------------------------------------------
@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db=Depends(get_db)):
    task = await task_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# ----------------------------------------------------------------
# UPDATE
# ----------------------------------------------------------------
@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: str, payload: TaskUpdate, db=Depends(get_db)):
    task = await task_service.update_task(db, task_id, payload)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# ----------------------------------------------------------------
# DELETE
# ----------------------------------------------------------------
@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str, db=Depends(get_db)):
    deleted = await task_service.delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")


# ----------------------------------------------------------------
# PAUSE / RESUME
# ----------------------------------------------------------------
@router.post("/{task_id}/pause", response_model=TaskResponse)
async def pause_task(task_id: str, db=Depends(get_db)):
    task = await task_service.pause_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/resume", response_model=TaskResponse)
async def resume_task(task_id: str, db=Depends(get_db)):
    task = await task_service.resume_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# ----------------------------------------------------------------
# LOCK — used by GitHub Actions before submitting to Kaggle
# ----------------------------------------------------------------
@router.post("/{task_id}/lock")
async def lock_task(task_id: str, db=Depends(get_db)):
    acquired = await task_service.lock_task(db, task_id)
    if not acquired:
        raise HTTPException(
            status_code=409,
            detail="Task is already locked or not in scheduled state"
        )
    return {"locked": True, "task_id": task_id}
