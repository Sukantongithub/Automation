"""
GitHub Actions Status Checker: Reconcile Running Kaggle Executions.
Runs on a separate schedule from dispatch_due_tasks.py.
Checks any executions currently marked 'running' in FastAPI/MongoDB,
queries `kaggle kernels status <slug>`, and if Kaggle finished with an error
or crashed before reporting back, pulls output logs and marks the execution failed.
"""
import os
import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Dict

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BACKEND_API_URL = os.getenv("BACKEND_API_URL", "").rstrip("/")
BACKEND_API_KEY = os.getenv("BACKEND_API_KEY", "")


def _headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if BACKEND_API_KEY:
        headers["X-API-Key"] = BACKEND_API_KEY
    return headers


def get_kaggle_status(kernel_slug: str) -> str:
    """Query `kaggle kernels status <slug>` and return lowercase status string."""
    result = subprocess.run(
        ["kaggle", "kernels", "status", kernel_slug],
        capture_output=True,
        text=True,
        check=True,
    )
    output = result.stdout.strip().lower()
    logger.info(f"Kaggle status for {kernel_slug}: {output}")
    return output


def fetch_kaggle_logs(kernel_slug: str) -> list[str]:
    """Download kernel output via `kaggle kernels output` and read any log text."""
    logs: list[str] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        subprocess.run(
            ["kaggle", "kernels", "output", kernel_slug, "-p", tmpdir],
            capture_output=True,
            text=True,
            check=False,
        )
        for file_path in Path(tmpdir).glob("*"):
            if file_path.is_file() and file_path.suffix in (".log", ".txt"):
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                logs.extend(content.splitlines()[-50:])
    return logs


def main():
    if not BACKEND_API_URL:
        raise SystemExit("BACKEND_API_URL environment variable is required.")

    with httpx.Client(timeout=30.0) as client:
        # Reconcile any executions that exceeded timeout_seconds + grace period
        try:
            to_resp = client.post(
                f"{BACKEND_API_URL}/api/v1/executions/reconcile-timeouts",
                headers=_headers(),
            )
            if to_resp.status_code == 200:
                timed_out = to_resp.json().get("timed_out_count", 0)
                if timed_out:
                    logger.info(f"Reconciled {timed_out} timed-out execution(s).")
        except Exception as exc:
            logger.warning(f"Timeout reconciliation check failed: {exc}")

        resp = client.get(
            f"{BACKEND_API_URL}/api/v1/executions/",
            params={"status": "running", "limit": 20},
            headers=_headers(),
        )
        resp.raise_for_status()
        running_execs = resp.json()

        if not running_execs:
            logger.info("No running executions to check.")
            return

        for ex in running_execs:
            exec_id = ex["id"]
            task_id = ex["task_id"]
            slug = ex.get("kaggle_notebook_id")
            if not slug:
                continue

            try:
                status_text = get_kaggle_status(slug)
            except Exception as exc:
                logger.warning(f"Failed to check Kaggle status for {slug}: {exc}")
                continue

            if "error" in status_text or "cancel" in status_text:
                logs = fetch_kaggle_logs(slug)
                logs.append(f"[StatusChecker] Kaggle reported: {status_text}")
                client.post(
                    f"{BACKEND_API_URL}/api/v1/executions/complete",
                    json={
                        "execution_id": exec_id,
                        "task_id": task_id,
                        "status": "failed",
                        "logs": logs,
                        "error_message": f"Kaggle kernel ended with status: {status_text}",
                    },
                    headers=_headers(),
                )
                logger.info(f"Marked execution {exec_id} as failed based on Kaggle status.")


if __name__ == "__main__":
    main()
