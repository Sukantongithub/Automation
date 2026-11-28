from pydantic import BaseModel, Field
from typing import Optional, Any, List
from datetime import datetime
from enum import Enum


class ExecutionStatus(str, Enum):
    running        = "running"
    completed      = "completed"
    failed         = "failed"
    timed_out      = "timed_out"
    needs_approval = "needs_approval"


class ExecutionCreate(BaseModel):
    """Posted by GitHub Actions when it submits a Kaggle notebook."""
    task_id:            str
    kaggle_notebook_id: Optional[str] = None


class ExecutionResultUpdate(BaseModel):
    """
    Posted by the Kaggle notebook when it finishes.
    Contains the result, logs, and final status.
    """
    execution_id:  str
    task_id:       str
    status:        ExecutionStatus
    result:        Optional[Any]       = None
    logs:          List[str]           = []
    completed_at:  Optional[datetime]  = None
    error_message: Optional[str]       = None


class ExecutionResponse(BaseModel):
    id:                 str
    task_id:            str
    task_name:          str
    status:             ExecutionStatus
    kaggle_notebook_id: Optional[str]  = None
    started_at:         datetime
    completed_at:       Optional[datetime] = None
    duration_seconds:   Optional[float]   = None
    result:             Optional[Any]      = None
    logs:               List[str]          = []
    error_message:      Optional[str]      = None
    retry_count:        int               = 0
