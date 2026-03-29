from __future__ import annotations

import asyncio
import logging
from typing import Any

from grocery_bot.config import settings
from grocery_bot.scrapers.coles import ColesScaler

logger = logging.getLogger(__name__)


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entry point for the Coles weekly specials scraper.

    Validates CRON_SECRET from query string parameters before running.
    Returns 403 if secret is missing or incorrect, 200 on success.
    """
    params: dict[str, str] = event.get("queryStringParameters") or {}
    secret = params.get("secret", "")

    if not settings.CRON_SECRET or secret != settings.CRON_SECRET:
        logger.warning("Scraper handler called with invalid or missing secret")
        return {"statusCode": 403, "body": "Forbidden"}

    scraper = ColesScaler()
    try:
        asyncio.run(scraper.run())
    except Exception:
        logger.exception("Unhandled exception in scraper_handler")

    return {"statusCode": 200, "body": "ok"}
