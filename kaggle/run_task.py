"""
Main Kaggle Notebook Task Executor (Phase 3).
Reads TASK_ID and EXECUTION_ID from environment variables,
loads Qwen3-4B locally, generates & validates a JSON plan,
executes the approved handler within the 3600s timeout,
and reports the result back to FastAPI.
"""
import os
import time
import signal
import logging
from typing import List

from model_loader import load_qwen_model
from plan_validator import plan_and_validate_task
from handlers import execute_approved_handler
from backend_client import BackendClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

MAX_TIMEOUT_SECONDS = int(os.getenv("MAX_TASK_TIMEOUT_SECONDS", "3600"))


class TaskTimeoutError(Exception):
    """Raised when task execution exceeds the configured timeout."""


def _timeout_handler(signum, frame):
    raise TaskTimeoutError("Task execution exceeded maximum allowed runtime.")


def run():
    task_id = os.getenv("TASK_ID", "").strip()
    execution_id = os.getenv("EXECUTION_ID", "").strip()

    if not task_id or not execution_id:
        raise SystemExit("TASK_ID and EXECUTION_ID environment variables are required.")

    client = BackendClient()
    logs: List[str] = []
    start_time = time.time()

    # Fetch task record
    logs.append(f"[Runner] Fetching task {task_id} for execution {execution_id}...")
    task = client.get_task(task_id)
    timeout_seconds = min(int(task.get("timeout_seconds", MAX_TIMEOUT_SECONDS)), MAX_TIMEOUT_SECONDS)

    # Set SIGALRM timeout on Linux (Kaggle runs Linux)
    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, _timeout_handler)
        signal.alarm(timeout_seconds)

    try:
        logs.append("[Runner] Checking GPU and loading Qwen3-4B locally...")
        model, tokenizer, gpu_info = load_qwen_model()
        logs.append(
            f"[Runner] Loaded Qwen3-4B on {gpu_info['gpu_name']} "
            f"(dtype={gpu_info['torch_dtype']}, 4bit={gpu_info['load_in_4bit']}, "
            f"free_vram={gpu_info['free_vram_gb']}GB)"
        )

        # Generate and validate structured JSON plan
        plan, planner_logs = plan_and_validate_task(model, tokenizer, task, max_retries=3)
        logs.extend(planner_logs)

        if plan is None:
            client.complete_execution(
                execution_id=execution_id,
                task_id=task_id,
                status="failed",
                logs=logs,
                error_message="AI planner failed to produce valid JSON after 3 attempts.",
            )
            return

        if not plan.can_execute_safely or plan.task_type == "unsupported":
            logs.append(f"[Runner] Task requires user approval: {plan.reason_if_unsafe}")
            client.complete_execution(
                execution_id=execution_id,
                task_id=task_id,
                status="needs_approval",
                result={"proposed_plan": plan.model_dump()},
                logs=logs,
                error_message=plan.reason_if_unsafe or "No approved handler matches this task.",
            )
            return

        # Check remaining time before handler execution
        elapsed = time.time() - start_time
        if elapsed >= timeout_seconds:
            raise TaskTimeoutError(f"Timed out after {elapsed:.1f}s before handler execution.")

        # Execute approved handler
        logs.append(f"[Runner] Executing approved handler '{plan.task_type}'...")
        result, handler_logs = execute_approved_handler(plan, model, tokenizer)
        logs.extend(handler_logs)

        elapsed = round(time.time() - start_time, 2)
        logs.append(f"[Runner] Task completed in {elapsed}s.")

        client.complete_execution(
            execution_id=execution_id,
            task_id=task_id,
            status="completed",
            result=result,
            logs=logs,
        )

    except TaskTimeoutError as exc:
        logs.append(f"[Runner] TIMED OUT: {exc}")
        client.complete_execution(
            execution_id=execution_id,
            task_id=task_id,
            status="timed_out",
            logs=logs,
            error_message=str(exc),
        )

    except Exception as exc:
        logger.exception("Task execution failed")
        logs.append(f"[Runner] FAILED: {exc}")
        client.complete_execution(
            execution_id=execution_id,
            task_id=task_id,
            status="failed",
            logs=logs,
            error_message=str(exc),
        )

    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)


if __name__ == "__main__":
    run()
