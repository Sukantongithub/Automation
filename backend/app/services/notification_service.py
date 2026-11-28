"""
Telegram Bot notification service.
Sends task lifecycle updates (started, completed, failed, timed_out, needs_approval)
while respecting Telegram's 4096-character limit and rate limits.
"""
import asyncio
import json
import logging
from typing import Any, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"
MAX_MESSAGE_LENGTH = 3900  # Leave headroom under Telegram's 4096 char limit


def _is_configured() -> bool:
    return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)


def _format_result_summary(result: Any) -> str:
    if result is None:
        return "No output data."
    if isinstance(result, dict):
        # Prefer human-readable summary fields produced by Phase 3 handlers
        for key in ("summary", "content", "recommendations", "report"):
            if key in result and isinstance(result[key], str):
                return result[key]
        return json.dumps(result, indent=2, default=str)
    return str(result)


def _truncate(text: str, limit: int = MAX_MESSAGE_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 20] + "\n\n...(truncated)"


async def send_telegram_message(text: str) -> bool:
    """
    Send a plain-text/HTML-free message to the configured Telegram chat.
    Handles 429 rate-limit responses gracefully and never raises into callers.
    """
    if not _is_configured():
        logger.debug("Telegram not configured; skipping notification.")
        return False

    url = f"{TELEGRAM_API_BASE}/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": _truncate(text),
        "disable_web_page_preview": True,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 429:
                retry_after = resp.json().get("parameters", {}).get("retry_after", 5)
                logger.warning(f"Telegram rate limited. Waiting {retry_after}s...")
                await asyncio.sleep(min(int(retry_after), 15))
                resp = await client.post(url, json=payload)

            if resp.status_code != 200:
                logger.error(f"Telegram API error ({resp.status_code}): {resp.text}")
                return False
            return True
    except Exception as exc:
        logger.error(f"Failed to send Telegram notification: {exc}")
        return False


async def notify_task_started(task_name: str, task_id: str, execution_id: str) -> bool:
    msg = (
        f"🚀 Task Started\n"
        f"Task: {task_name}\n"
        f"Task ID: {task_id}\n"
        f"Execution ID: {execution_id}"
    )
    return await send_telegram_message(msg)


async def notify_task_completed(
    task_name: str,
    duration_seconds: Optional[float],
    result: Any,
) -> bool:
    dur_str = f"{round(duration_seconds, 1)}s" if duration_seconds is not None else "—"
    summary = _format_result_summary(result)
    msg = (
        f"✅ Task Completed: {task_name}\n"
        f"Duration: {dur_str}\n\n"
        f"Summary:\n{summary}"
    )
    return await send_telegram_message(msg)


async def notify_task_failed(task_name: str, error_message: Optional[str]) -> bool:
    err = error_message or "Unknown error"
    msg = (
        f"❌ Task Failed: {task_name}\n\n"
        f"Error:\n{err}"
    )
    return await send_telegram_message(msg)


async def notify_task_timed_out(task_name: str, duration_seconds: Optional[float]) -> bool:
    dur_str = f"{round(duration_seconds, 1)}s" if duration_seconds is not None else "—"
    msg = (
        f"⏱️ Task Timed Out: {task_name}\n"
        f"Elapsed: {dur_str}\n"
        f"Stopped at maximum runtime limit."
    )
    return await send_telegram_message(msg)


async def notify_task_needs_approval(task_name: str, reason: Optional[str]) -> bool:
    msg = (
        f"⚠️ Task Needs Approval: {task_name}\n\n"
        f"Reason: {reason or 'No approved handler matched this instruction.'}\n"
        f"Please review and update the task in the dashboard."
    )
    return await send_telegram_message(msg)
