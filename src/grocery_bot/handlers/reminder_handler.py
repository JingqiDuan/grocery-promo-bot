from __future__ import annotations

import asyncio
import logging
from typing import Any

from grocery_bot.config import settings
from grocery_bot.reminders.checker import check_and_send_reminders

logger = logging.getLogger(__name__)


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entry point for the reminder cron job.

    Validates CRON_SECRET from query string parameters before running.
    Returns 403 if secret is missing or incorrect, 200 on success.
    """
    params: dict[str, str] = event.get("queryStringParameters") or {}
    secret = params.get("secret", "")

    if not settings.CRON_SECRET or secret != settings.CRON_SECRET:
        logger.warning("Reminder handler called with invalid or missing secret")
        return {"statusCode": 403, "body": "Forbidden"}

    try:
        asyncio.run(check_and_send_reminders())
    except Exception:
        logger.exception("Unhandled exception in reminder_handler")

    return {"statusCode": 200, "body": "ok"}
