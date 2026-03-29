from __future__ import annotations

from typing import Optional

from postgrest.exceptions import APIError

from grocery_bot.database.client import get_supabase


class AlreadyFlaggedError(Exception):
    """Raised when a user tries to flag a promotion they already flagged."""


def flag_promotion(promotion_id: int, user_id: int, reason: Optional[str] = None) -> int:
    """
    Insert a community_flag record. Raises AlreadyFlaggedError if already flagged.
    Increments flag_count on community_promotions.
    Returns the new flag_count.
    """
    client = get_supabase()

    # Check for existing flag
    existing = (
        client.table("community_flags")
        .select("id")
        .eq("promotion_id", promotion_id)
        .eq("user_id", user_id)
        .maybe_single()
        .execute()
    )
    if existing.data is not None:
        raise AlreadyFlaggedError(
            f"User {user_id} already flagged promotion {promotion_id}"
        )

    # Insert flag
    flag_data: dict = {
        "promotion_id": promotion_id,
        "user_id": user_id,
        "reason": reason,
    }
    client.table("community_flags").insert(flag_data).execute()

    # Increment flag_count
    promo_result = (
        client.table("community_promotions")
        .select("flag_count")
        .eq("id", promotion_id)
        .single()
        .execute()
    )
    new_count = promo_result.data["flag_count"] + 1
    client.table("community_promotions").update({"flag_count": new_count}).eq(
        "id", promotion_id
    ).execute()

    return new_count


def get_flag_count(promotion_id: int) -> int:
    """Return the current flag_count for a community promotion."""
    client = get_supabase()
    result = (
        client.table("community_promotions")
        .select("flag_count")
        .eq("id", promotion_id)
        .single()
        .execute()
    )
    return result.data["flag_count"]
