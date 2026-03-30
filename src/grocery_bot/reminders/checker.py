from __future__ import annotations

import asyncio
import datetime
import logging

import telegram

from grocery_bot.config import settings
from grocery_bot.database.promotions import (
    get_expiring_promotions,
    mark_expired_promotions,
    set_reminder_sent,
)
from grocery_bot.database.users import get_user
from grocery_bot.i18n import get_string

logger = logging.getLogger(__name__)


async def check_and_send_reminders(now: datetime.datetime | None = None) -> None:
    """Send 24h and 1h expiry reminders for active promotions, then mark expired.

    Args:
        now: Override current UTC time (used in tests for deterministic behaviour).
    """
    bot = telegram.Bot(token=settings.TELEGRAM_BOT_TOKEN)
    promotions = get_expiring_promotions(hours=24)
    if now is None:
        now = datetime.datetime.utcnow()

    async with bot:
        for promo in promotions:
            if promo.expiry_date is None or promo.id is None:
                continue

            # Calculate hours until end of expiry_date (midnight UTC)
            expiry_dt = datetime.datetime.combine(
                promo.expiry_date, datetime.time.max
            )
            hours_remaining = (expiry_dt - now).total_seconds() / 3600

            bitmask = promo.reminder_sent
            sent_any = False

            if hours_remaining <= 1 and not (bitmask & 2):
                reminder_key = "REMINDER_1H"
                new_bitmask = bitmask | 2
            elif hours_remaining <= 24 and not (bitmask & 1):
                reminder_key = "REMINDER_24H"
                new_bitmask = bitmask | 1
            else:
                continue

            # Look up user language for bilingual reminder
            user = get_user(promo.user_id)
            language = user.language if user else "auto"

            text = get_string(reminder_key, language).format(
                store_name=promo.store_name,
                item_name=promo.item_name,
                expiry_date=promo.expiry_date.isoformat(),
            )

            try:
                await bot.send_message(
                    chat_id=promo.user_id,
                    text=text,
                    parse_mode="Markdown",
                )
                set_reminder_sent(promo.id, new_bitmask)
                sent_any = True
                logger.info(
                    "Sent %s reminder for promo %d to user %d",
                    reminder_key,
                    promo.id,
                    promo.user_id,
                )
            except telegram.error.TelegramError as exc:
                logger.warning(
                    "Failed to send reminder for promo %d to user %d: %s",
                    promo.id,
                    promo.user_id,
                    exc,
                )

    mark_expired_promotions()
    logger.info("Reminder check complete. Marked expired promotions.")
