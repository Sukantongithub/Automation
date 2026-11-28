"""
Backend API client used inside the Kaggle notebook to:
1. Fetch the task definition from FastAPI
2. Report execution completion / failure / timeout / needs_approval
"""
import os
import logging
from typing import Dict, Any, List, Optional
import httpx

logger = logging.getLogger(__name__)


class BackendClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.base_url = (base_url or os.getenv("BACKEND_API_URL", "http://localhost:8000")).rstrip("/")
        self.api_key = api_key or os.getenv("BACKEND_API_KEY", "")
        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    def get_task(self, task_id: str) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/tasks/{task_id}"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(url, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def complete_execution(
        self,
        execution_id: str,
        task_id: str,
        status: str,
        result: Optional[Any] = None,
        logs: Optional[List[str]] = None,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/executions/complete"
        payload = {
            "execution_id": execution_id,
            "task_id": task_id,
            "status": status,
            "result": result,
            "logs": logs or [],
            "error_message": error_message,
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload, headers=self._headers())
            resp.raise_for_status()
            return resp.json()
