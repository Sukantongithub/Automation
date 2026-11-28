from fastapi import APIRouter, Depends
from app.core.database import get_db
from datetime import datetime

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "AI Task Automation Platform",
    }


@router.get("/health/db")
async def db_health(db=Depends(get_db)):
    try:
        await db.command("ping")
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": str(e)}
