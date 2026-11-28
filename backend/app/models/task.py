from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime
from enum import Enum


class TaskFrequency(str, Enum):
    once = "once"
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


class TaskStatus(str, Enum):
    scheduled = "scheduled"
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    timed_out = "timed_out"
    paused = "paused"
    needs_approval = "needs_approval"


class TaskType(str, Enum):
    search_jobs = "search_jobs"
    search_and_summarize = "search_and_summarize"
    generate_content = "generate_content"
    generate_recommendation = "generate_recommendation"
    generate_report = "generate_report"
    fetch_rss = "fetch_rss"
    process_dataset = "process_dataset"
    train_model = "train_model"
    run_notebook = "run_notebook"


class TaskSchedule(BaseModel):
    frequency: TaskFrequency
    time: str = "08:00"                   # HH:MM format
    timezone: str = "Asia/Kolkata"
    day_of_week: Optional[str] = None     # monday, tuesday ...
    day_of_month: Optional[int] = None    # 1-31


class TaskExecution(BaseModel):
    execution_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.scheduled
    logs: List[str] = []
    result: Optional[Any] = None
    kaggle_notebook_id: Optional[str] = None
    retry_count: int = 0


class TaskCreate(BaseModel):
    instruction: str                             # original natural-language input
    task_name: str
    task_type: TaskType
    schedule: TaskSchedule
    parameters: Dict[str, Any] = {}
    notification_channel: str = "telegram"
    timeout_seconds: int = 3600


class TaskUpdate(BaseModel):
    task_name: Optional[str] = None
    instruction: Optional[str] = None
    task_type: Optional[TaskType] = None
    schedule: Optional[TaskSchedule] = None
    parameters: Optional[Dict[str, Any]] = None
    timeout_seconds: Optional[int] = None


class TaskResponse(BaseModel):
    id: str
    instruction: str
    task_name: str
    task_type: TaskType
    schedule: TaskSchedule
    parameters: Dict[str, Any]
    status: TaskStatus
    notification_channel: str
    timeout_seconds: int
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    execution_history: List[TaskExecution] = []


class ParsedInstruction(BaseModel):
    """Result of deterministic instruction parsing."""
    task_name: str
    suggested_task_type: Optional[TaskType] = None
    schedule: TaskSchedule
    parameters: Dict[str, Any] = {}
    confidence: float = 0.0              # 0.0 to 1.0
    warnings: List[str] = []
