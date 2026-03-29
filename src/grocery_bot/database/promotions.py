from __future__ import annotations

import datetime
from typing import Any

from grocery_bot.database.client import get_supabase
from grocery_bot.database.models import UserPromotion


def insert_promotion(user_id: int, promo: UserPromotion) -> int:
    """Insert a user promotion and return its new id."""
    client = get_supabase()
    data: dict[str, Any] = {
        "user_id": user_id,
        "store_name": promo.store_name,
        "item_name": promo.item_name,
        "description": promo.description,
        "discount_type": promo.discount_type,
        "discount_value": promo.discount_value,
        "original_price": promo.original_price,
        "sale_price": promo.sale_price,
        "unit_quantity": promo.unit_quantity,
        "member_card_req": promo.member_card_req,
        "stock_limited": promo.stock_limited,
        "expiry_date": promo.expiry_date.isoformat() if promo.expiry_date else None,
        "status": promo.status,
        "reminder_sent": promo.reminder_sent,
        "source": promo.source,
        "notes": promo.notes,
    }
    result = client.table("user_promotions").insert(data).execute()
    return result.data[0]["id"]


def get_user_promotions(user_id: int, filters: dict[str, Any]) -> list[UserPromotion]:
    """Return promotions for a user, optionally filtered by status/store/etc."""
    client = get_supabase()
    query = client.table("user_promotions").select("*").eq("user_id", user_id)

    if "status" in filters:
        query = query.eq("status", filters["status"])
    if "store_name" in filters:
        query = query.ilike("store_name", f"%{filters['store_name']}%")
    if "item_name" in filters:
        query = query.ilike("item_name", f"%{filters['item_name']}%")

    result = query.order("expiry_date", desc=False).execute()
    return [UserPromotion(**row) for row in result.data]


def update_promotion_status(id: int, status: str) -> None:
    """Update a promotion's status (active/used/expired)."""
    client = get_supabase()
    client.table("user_promotions").update({"status": status}).eq("id", id).execute()


def get_expiring_promotions(hours: int) -> list[UserPromotion]:
    """Return active promotions expiring within the next `hours` hours."""
    client = get_supabase()
    now = datetime.datetime.utcnow()
    cutoff = now + datetime.timedelta(hours=hours)

    result = (
        client.table("user_promotions")
        .select("*")
        .eq("status", "active")
        .lte("expiry_date", cutoff.date().isoformat())
        .gte("expiry_date", now.date().isoformat())
        .execute()
    )
    return [UserPromotion(**row) for row in result.data]


def set_reminder_sent(id: int, bitmask: int) -> None:
    """Update the reminder_sent bitmask for a promotion."""
    client = get_supabase()
    client.table("user_promotions").update({"reminder_sent": bitmask}).eq("id", id).execute()


def mark_expired_promotions() -> None:
    """Mark all active promotions whose expiry_date has passed as expired."""
    client = get_supabase()
    today = datetime.date.today().isoformat()
    client.table("user_promotions").update({"status": "expired"}).eq(
        "status", "active"
    ).lt("expiry_date", today).execute()
