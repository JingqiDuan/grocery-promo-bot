from __future__ import annotations

import datetime
from typing import Optional

from pydantic import BaseModel


class UserRow(BaseModel):
    id: Optional[int] = None
    telegram_id: int
    username: Optional[str] = None
    status: str = "pending"
    language: str = "auto"
    daily_msg_count: int = 0
    last_msg_date: Optional[datetime.date] = None
    reminder_hours: list[int] = [24]
    created_at: Optional[datetime.datetime] = None


class UserPromotion(BaseModel):
    id: Optional[int] = None
    user_id: int
    store_name: str
    item_name: str
    description: Optional[str] = None
    discount_type: Optional[str] = None
    discount_value: Optional[float] = None
    original_price: Optional[float] = None
    sale_price: Optional[float] = None
    unit_quantity: Optional[str] = None
    member_card_req: bool = False
    stock_limited: bool = False
    expiry_date: Optional[datetime.date] = None
    status: str = "active"
    reminder_sent: int = 0
    source: str = "manual"
    notes: Optional[str] = None
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None


class CommunityPromotion(BaseModel):
    id: Optional[int] = None
    shared_by: Optional[int] = None
    store_name: str
    item_name: str
    description: Optional[str] = None
    discount_type: Optional[str] = None
    discount_value: Optional[float] = None
    original_price: Optional[float] = None
    sale_price: Optional[float] = None
    unit_quantity: Optional[str] = None
    member_card_req: bool = False
    stock_limited: bool = False
    expiry_date: Optional[datetime.date] = None
    source: str = "user"
    flag_count: int = 0
    upvote_count: int = 0
    telegram_msg_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None


class CommunityFlag(BaseModel):
    id: Optional[int] = None
    promotion_id: int
    user_id: int
    reason: Optional[str] = None
    created_at: Optional[datetime.datetime] = None


class InviteCode(BaseModel):
    id: Optional[int] = None
    code: str
    created_by: Optional[int] = None
    uses_remaining: int = 1
    expires_at: Optional[datetime.datetime] = None
    created_at: Optional[datetime.datetime] = None


class ScraperRun(BaseModel):
    id: Optional[int] = None
    scraper_name: str
    status: str
    deals_found: int = 0
    error_message: Optional[str] = None
    started_at: Optional[datetime.datetime] = None
    finished_at: Optional[datetime.datetime] = None
