from __future__ import annotations

import datetime
from typing import Any, Optional

from grocery_bot.database.client import get_supabase
from grocery_bot.database.models import CommunityPromotion, UserPromotion


def share_promotion(promo_id: int, shared_by: int) -> int:
    """
    Copy a user_promotion to community_promotions.
    Returns the new community_promotions id.
    """
    client = get_supabase()

    # Fetch the source promotion
    source_result = (
        client.table("user_promotions").select("*").eq("id", promo_id).single().execute()
    )
    src = source_result.data

    data: dict[str, Any] = {
        "shared_by": shared_by,
        "store_name": src["store_name"],
        "item_name": src["item_name"],
        "description": src.get("description"),
        "discount_type": src.get("discount_type"),
        "discount_value": src.get("discount_value"),
        "original_price": src.get("original_price"),
        "sale_price": src.get("sale_price"),
        "unit_quantity": src.get("unit_quantity"),
        "member_card_req": src.get("member_card_req", False),
        "stock_limited": src.get("stock_limited", False),
        "expiry_date": src.get("expiry_date"),
        "source": "user",
        "flag_count": 0,
        "upvote_count": 0,
        "notes": src.get("notes"),
    }

    result = client.table("community_promotions").insert(data).execute()
    return result.data[0]["id"]


def get_community_promotions(filters: dict[str, Any]) -> list[CommunityPromotion]:
    """Return community promotions with optional filters."""
    client = get_supabase()
    query = client.table("community_promotions").select("*")

    if "store_name" in filters:
        query = query.ilike("store_name", f"%{filters['store_name']}%")
    if "item_name" in filters:
        query = query.ilike("item_name", f"%{filters['item_name']}%")
    if "source" in filters:
        query = query.eq("source", filters["source"])

    result = query.order("created_at", desc=True).execute()
    return [CommunityPromotion(**row) for row in result.data]


def update_telegram_msg_id(community_id: int, msg_id: int) -> None:
    """Store the Telegram message ID after posting to the channel."""
    client = get_supabase()
    client.table("community_promotions").update({"telegram_msg_id": msg_id}).eq(
        "id", community_id
    ).execute()


def remove_community_promotion(id: int) -> None:
    """Delete a community promotion by id."""
    client = get_supabase()
    client.table("community_promotions").delete().eq("id", id).execute()


def upsert_scraped_deals(deals: list[dict[str, Any]], scraper_name: str) -> None:
    """
    Insert or update scraped deals into community_promotions.
    Matches on store_name + item_name + expiry_date to avoid duplicates.
    """
    client = get_supabase()
    today = datetime.date.today().isoformat()

    for deal in deals:
        data: dict[str, Any] = {
            "store_name": deal.get("store_name", scraper_name),
            "item_name": deal["item_name"],
            "description": deal.get("description"),
            "discount_type": deal.get("discount_type"),
            "discount_value": deal.get("discount_value"),
            "original_price": deal.get("original_price"),
            "sale_price": deal.get("sale_price"),
            "unit_quantity": deal.get("unit_quantity"),
            "member_card_req": deal.get("member_card_req", False),
            "stock_limited": deal.get("stock_limited", False),
            "expiry_date": deal.get("expiry_date"),
            "source": "scraper",
            "flag_count": 0,
            "upvote_count": 0,
            "notes": deal.get("notes"),
        }
        # upsert on store+item+expiry to deduplicate
        client.table("community_promotions").upsert(
            data,
            on_conflict="store_name,item_name,expiry_date",
            ignore_duplicates=False,
        ).execute()
