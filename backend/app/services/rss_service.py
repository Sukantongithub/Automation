from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime
from typing import List, Optional
import feedparser
import logging

from app.models.rss import RssFeedCreate, RssFeedUpdate, RssFeedResponse, RssFeedItem

logger = logging.getLogger(__name__)

COLLECTION = "rss_feeds"


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


async def create_feed(db: AsyncIOMotorDatabase, payload: RssFeedCreate) -> RssFeedResponse:
    now = datetime.utcnow()
    doc = {
        "name": payload.name,
        "url": str(payload.url),
        "summary_frequency": payload.summary_frequency.value,
        "summary_time": payload.summary_time,
        "timezone": payload.timezone,
        "notification_channel": payload.notification_channel,
        "is_active": True,
        "last_fetched_at": None,
        "last_summary": None,
        "item_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    result = await db[COLLECTION].insert_one(doc)
    doc["_id"] = result.inserted_id
    return RssFeedResponse(**_serialize(doc))


async def get_feeds(db: AsyncIOMotorDatabase) -> List[RssFeedResponse]:
    cursor = db[COLLECTION].find({}).sort("created_at", -1)
    feeds = []
    async for doc in cursor:
        feeds.append(RssFeedResponse(**_serialize(doc)))
    return feeds


async def get_feed(db: AsyncIOMotorDatabase, feed_id: str) -> Optional[RssFeedResponse]:
    try:
        doc = await db[COLLECTION].find_one({"_id": ObjectId(feed_id)})
    except Exception:
        return None
    if not doc:
        return None
    return RssFeedResponse(**_serialize(doc))


async def delete_feed(db: AsyncIOMotorDatabase, feed_id: str) -> bool:
    try:
        result = await db[COLLECTION].delete_one({"_id": ObjectId(feed_id)})
        return result.deleted_count == 1
    except Exception:
        return False


async def fetch_feed_preview(url: str, limit: int = 5) -> List[RssFeedItem]:
    """Fetch and parse an RSS feed, return top N items."""
    try:
        parsed = feedparser.parse(url)
        items = []
        for entry in parsed.entries[:limit]:
            items.append(RssFeedItem(
                title=entry.get("title", "No title"),
                link=entry.get("link", ""),
                published=entry.get("published", None),
                summary=entry.get("summary", "")[:300] if entry.get("summary") else None,
            ))
        return items
    except Exception as e:
        logger.error(f"Failed to fetch RSS feed {url}: {e}")
        return []
