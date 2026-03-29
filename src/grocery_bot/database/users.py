from __future__ import annotations

import datetime
from typing import Optional

from grocery_bot.config import settings
from grocery_bot.database.client import get_supabase
from grocery_bot.database.models import UserRow


def get_user(telegram_id: int) -> Optional[UserRow]:
    """Return UserRow for the given telegram_id, or None if not found."""
    client = get_supabase()
    result = (
        client.table("users")
        .select("*")
        .eq("telegram_id", telegram_id)
        .maybe_single()
        .execute()
    )
    if result.data is None:
        return None
    return UserRow(**result.data)


def create_user(
    telegram_id: int,
    username: Optional[str] = None,
    invite_code: Optional[str] = None,
) -> UserRow:
    """Create a new user. Validates invite code if provided."""
    status = "pending"
    if invite_code and validate_invite_code(invite_code):
        status = "active"

    client = get_supabase()
    data = {
        "telegram_id": telegram_id,
        "username": username,
        "status": status,
        "language": "auto",
        "daily_msg_count": 0,
        "reminder_hours": [24],
    }
    result = client.table("users").insert(data).execute()
    return UserRow(**result.data[0])


def update_user_status(telegram_id: int, status: str) -> None:
    """Update user status to one of: pending, active, banned."""
    client = get_supabase()
    client.table("users").update({"status": status}).eq("telegram_id", telegram_id).execute()


def increment_msg_count(telegram_id: int) -> bool:
    """Increment message count for today. Returns False if over DAILY_MSG_LIMIT."""
    client = get_supabase()
    today = datetime.date.today().isoformat()

    result = (
        client.table("users")
        .select("daily_msg_count,last_msg_date")
        .eq("telegram_id", telegram_id)
        .single()
        .execute()
    )
    row = result.data
    last_date = row.get("last_msg_date")
    count = row.get("daily_msg_count", 0)

    # Reset count if last message was on a different day
    if last_date != today:
        count = 0

    if count >= settings.DAILY_MSG_LIMIT:
        return False

    client.table("users").update(
        {"daily_msg_count": count + 1, "last_msg_date": today}
    ).eq("telegram_id", telegram_id).execute()
    return True


def reset_daily_count_if_needed(telegram_id: int) -> None:
    """Reset daily_msg_count to 0 if last_msg_date is not today."""
    client = get_supabase()
    today = datetime.date.today().isoformat()

    result = (
        client.table("users")
        .select("last_msg_date")
        .eq("telegram_id", telegram_id)
        .single()
        .execute()
    )
    if result.data.get("last_msg_date") != today:
        client.table("users").update(
            {"daily_msg_count": 0, "last_msg_date": today}
        ).eq("telegram_id", telegram_id).execute()


def update_user_language(telegram_id: int, language: str) -> None:
    """Update user's preferred language (auto/en/zh)."""
    client = get_supabase()
    client.table("users").update({"language": language}).eq("telegram_id", telegram_id).execute()


def validate_invite_code(code: str) -> bool:
    """
    Check if invite code is valid (uses_remaining > 0 or -1, not expired).
    Decrements uses_remaining on success.
    Returns True if valid and successfully consumed.
    """
    client = get_supabase()
    result = (
        client.table("invite_codes")
        .select("*")
        .eq("code", code)
        .maybe_single()
        .execute()
    )
    if result.data is None:
        return False

    row = result.data
    uses = row.get("uses_remaining", 0)
    expires_at = row.get("expires_at")

    if uses == 0:
        return False

    if expires_at is not None:
        expiry = datetime.datetime.fromisoformat(expires_at)
        if expiry < datetime.datetime.utcnow():
            return False

    # Decrement uses_remaining (unless unlimited == -1)
    if uses != -1:
        client.table("invite_codes").update({"uses_remaining": uses - 1}).eq("code", code).execute()

    return True


def create_invite_code(
    code: str,
    created_by: int,
    uses_remaining: int = 1,
    expires_at: Optional[datetime.datetime] = None,
) -> None:
    """Insert a new invite code into the database."""
    client = get_supabase()
    data: dict = {
        "code": code,
        "created_by": created_by,
        "uses_remaining": uses_remaining,
    }
    if expires_at is not None:
        data["expires_at"] = expires_at.isoformat()
    client.table("invite_codes").insert(data).execute()
