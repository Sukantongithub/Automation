"""
GitHub Actions Controller: Dispatch Due Tasks to Kaggle.
1. Fetches due tasks from FastAPI (/api/v1/tasks/due)
2. Acquires atomic lock per task (/api/v1/tasks/{id}/lock)
3. Starts an execution record (/api/v1/executions/start)
4. Stages Kaggle kernel files with TASK_ID & EXECUTION_ID and pushes via Kaggle CLI
5. Exits immediately without waiting for Kaggle execution to finish
"""
import json
import os
import shutil
import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BACKEND_API_URL = os.getenv("BACKEND_API_URL", "").rstrip("/")
BACKEND_API_KEY = os.getenv("BACKEND_API_KEY", "")
KAGGLE_USERNAME = os.getenv("KAGGLE_USERNAME", "")
KAGGLE_KERNEL_SLUG = os.getenv("KAGGLE_KERNEL_SLUG", "")
REPO_ROOT = Path(__file__).resolve().parents[2]
KAGGLE_DIR = REPO_ROOT / "kaggle"


def _headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if BACKEND_API_KEY:
        headers["X-API-Key"] = BACKEND_API_KEY
    return headers


def submit_to_kaggle(task_id: str, execution_id: str) -> str:
    """
    Stage a temporary copy of kaggle/ with runtime env vars injected into
    an entrypoint wrapper, then run `kaggle kernels push`.
    """
    if not KAGGLE_KERNEL_SLUG:
        raise RuntimeError("KAGGLE_KERNEL_SLUG is not set.")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        for item in KAGGLE_DIR.iterdir():
            if item.is_file():
                shutil.copy2(item, tmp_path / item.name)

        # Write a small bootstrapper as the kernel code_file so TASK_ID and EXECUTION_ID
        # are passed into run_task.py without hardcoding secrets in the repository.
        bootstrap_code = f'''import os
os.environ["TASK_ID"] = {json.dumps(task_id)}
os.environ["EXECUTION_ID"] = {json.dumps(execution_id)}
os.environ["BACKEND_API_URL"] = {json.dumps(BACKEND_API_URL)}
os.environ["BACKEND_API_KEY"] = {json.dumps(BACKEND_API_KEY)}

from run_task import run
if __name__ == "__main__":
    run()
'''
        (tmp_path / "kaggle_entrypoint.py").write_text(bootstrap_code, encoding="utf-8")

        meta_path = tmp_path / "kernel-metadata.json"
        metadata: Dict[str, Any] = json.loads(meta_path.read_text(encoding="utf-8"))
        metadata["id"] = KAGGLE_KERNEL_SLUG
        metadata["code_file"] = "kaggle_entrypoint.py"
        meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        result = subprocess.run(
            ["kaggle", "kernels", "push", "-p", str(tmp_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        logger.info(f"Kaggle push output: {result.stdout.strip()}")
        return KAGGLE_KERNEL_SLUG


def main():
    if not BACKEND_API_URL:
        raise SystemExit("BACKEND_API_URL environment variable is required.")

    with httpx.Client(timeout=30.0) as client:
        # Recover any tasks stuck in 'queued' for >30m before checking due tasks
        try:
            rec_resp = client.post(
                f"{BACKEND_API_URL}/api/v1/tasks/recover-missed",
                headers=_headers(),
            )
            if rec_resp.status_code == 200:
                recovered = rec_resp.json().get("recovered_count", 0)
                if recovered:
                    logger.info(f"Recovered {recovered} stale queued task(s).")
        except Exception as exc:
            logger.warning(f"Missed-task recovery check failed: {exc}")

        logger.info(f"Checking due tasks at {BACKEND_API_URL}/api/v1/tasks/due")
        resp = client.get(f"{BACKEND_API_URL}/api/v1/tasks/due", headers=_headers())
        resp.raise_for_status()
        due_tasks = resp.json()

        if not due_tasks:
            logger.info("No due tasks found. Exiting.")
            return

        logger.info(f"Found {len(due_tasks)} due task(s).")

        for task in due_tasks:
            task_id = task["id"]
            task_name = task.get("task_name", task_id)

            # 1. Acquire atomic lock
            lock_resp = client.post(
                f"{BACKEND_API_URL}/api/v1/tasks/{task_id}/lock",
                headers=_headers(),
            )
            if lock_resp.status_code == 409:
                logger.info(f"Task {task_id} ({task_name}) already locked. Skipping.")
                continue
            lock_resp.raise_for_status()

            # 2. Create execution record
            start_resp = client.post(
                f"{BACKEND_API_URL}/api/v1/executions/start",
                json={
                    "task_id": task_id,
                    "kaggle_notebook_id": KAGGLE_KERNEL_SLUG or None,
                },
                headers=_headers(),
            )
            start_resp.raise_for_status()
            execution = start_resp.json()
            execution_id = execution["id"]
            logger.info(f"Started execution {execution_id} for task {task_id}.")

            # 3. Submit to Kaggle and exit
            try:
                slug = submit_to_kaggle(task_id=task_id, execution_id=execution_id)
                logger.info(f"Submitted task {task_id} to Kaggle kernel '{slug}'.")
            except Exception as exc:
                logger.error(f"Kaggle submission failed for task {task_id}: {exc}")
                client.post(
                    f"{BACKEND_API_URL}/api/v1/executions/complete",
                    json={
                        "execution_id": execution_id,
                        "task_id": task_id,
                        "status": "failed",
                        "logs": [f"[GitHub Actions] Kaggle submission failed: {exc}"],
                        "error_message": str(exc),
                    },
                    headers=_headers(),
                )


if __name__ == "__main__":
    main()
