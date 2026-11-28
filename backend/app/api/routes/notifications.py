from fastapi import APIRouter, Depends, HTTPException
from app.core.config import settings
from app.core.security import verify_api_key
from app.services.notification_service import send_telegram_message

router = APIRouter(prefix="/notifications", tags=["Notifications"], dependencies=[Depends(verify_api_key)])


@router.get("/status")
async def notification_status():
    """Return whether Telegram credentials are configured (never returns the token)."""
    configured = bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)
    return {
        "telegram_configured": configured,
        "chat_id_set": bool(settings.TELEGRAM_CHAT_ID),
    }


@router.post("/test")
async def send_test_notification():
    """Send a test Telegram message using backend .env credentials."""
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        raise HTTPException(
            status_code=400,
            detail="TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in backend .env",
        )
    ok = await send_telegram_message(
        "🔔 Test notification from AI Task Automation Platform! Your Telegram bot is connected."
    )
    if not ok:
        raise HTTPException(
            status_code=502,
            detail="Failed to send Telegram message. Check bot token, chat ID, and ensure you sent /start to your bot.",
        )
    return {"sent": True}
