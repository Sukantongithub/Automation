"""
API Key authentication dependency for protecting backend endpoints
called by GitHub Actions, Kaggle notebooks, and production clients.
"""
import hmac
from fastapi import Header, HTTPException, status
from app.core.config import settings


async def verify_api_key(x_api_key: str = Header(default="")) -> None:
    """
    Require X-API-Key header when BACKEND_API_KEY is configured.
    If BACKEND_API_KEY is empty (local development), allow requests through.
    """
    expected = settings.BACKEND_API_KEY
    if not expected:
        return

    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )
