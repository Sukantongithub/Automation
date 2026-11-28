from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class RssFrequency(str, Enum):
    daily = "daily"
    weekly = "weekly"


class RssFeedCreate(BaseModel):
    name: str
    url: str
    summary_frequency: RssFrequency = RssFrequency.daily
    summary_time: str = "08:00"
    timezone: str = "Asia/Kolkata"
    notification_channel: str = "telegram"


class RssFeedUpdate(BaseModel):
    name: Optional[str] = None
    summary_frequency: Optional[RssFrequency] = None
    summary_time: Optional[str] = None
    timezone: Optional[str] = None


class RssFeedItem(BaseModel):
    title: str
    link: str
    published: Optional[str] = None
    summary: Optional[str] = None


class RssFeedResponse(BaseModel):
    id: str
    name: str
    url: str
    summary_frequency: RssFrequency
    summary_time: str
    timezone: str
    notification_channel: str
    is_active: bool
    last_fetched_at: Optional[datetime] = None
    last_summary: Optional[str] = None
    item_count: int = 0
    created_at: datetime
    updated_at: datetime
