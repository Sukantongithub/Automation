from fastapi import APIRouter, Depends, HTTPException
from typing import List

from app.core.database import get_db
from app.core.security import verify_api_key
from app.models.rss import RssFeedCreate, RssFeedResponse, RssFeedItem
from app.services import rss_service

router = APIRouter(prefix="/rss", tags=["RSS Feeds"], dependencies=[Depends(verify_api_key)])


@router.post("/", response_model=RssFeedResponse, status_code=201)
async def create_feed(payload: RssFeedCreate, db=Depends(get_db)):
    return await rss_service.create_feed(db, payload)


@router.get("/", response_model=List[RssFeedResponse])
async def list_feeds(db=Depends(get_db)):
    return await rss_service.get_feeds(db)


@router.get("/{feed_id}", response_model=RssFeedResponse)
async def get_feed(feed_id: str, db=Depends(get_db)):
    feed = await rss_service.get_feed(db, feed_id)
    if not feed:
        raise HTTPException(status_code=404, detail="Feed not found")
    return feed


@router.delete("/{feed_id}", status_code=204)
async def delete_feed(feed_id: str, db=Depends(get_db)):
    deleted = await rss_service.delete_feed(db, feed_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Feed not found")


@router.post("/preview", response_model=List[RssFeedItem])
async def preview_feed(body: dict):
    """Fetch and preview an RSS feed URL before saving."""
    url = body.get("url", "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="url is required")
    items = await rss_service.fetch_feed_preview(url)
    if not items:
        raise HTTPException(status_code=422, detail="Could not fetch or parse feed")
    return items
