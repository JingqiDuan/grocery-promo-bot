from __future__ import annotations

from grocery_bot.config import settings
from grocery_bot.database.users import increment_msg_count


async def check_rate_limit(telegram_id: int) -> bool:
    """Return True if user is within daily message limit, False if exceeded.

    Admin is always allowed. Calls increment_msg_count which handles 24h reset.
    """
    if telegram_id == settings.TELEGRAM_ADMIN_ID:
        return True
    return increment_msg_count(telegram_id)
