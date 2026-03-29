from __future__ import annotations

import asyncio
import base64
import json
import logging
from typing import Any

import telegram
from telegram.ext import Application, ContextTypes

from grocery_bot.config import settings
from grocery_bot.telegram.router import route_update

logger = logging.getLogger(__name__)


async def _process_update(update_data: dict[str, Any]) -> None:
    """Build a minimal Application context and dispatch the update."""
    app = (
        Application.builder()
        .token(settings.TELEGRAM_BOT_TOKEN)
        .build()
    )
    update = telegram.Update.de_json(update_data, app.bot)
    if update is None:
        return
    async with app:
        context = ContextTypes.DEFAULT_TYPE(
            application=app,
            chat_id=update.effective_chat.id if update.effective_chat else None,
            user_id=update.effective_user.id if update.effective_user else None,
        )
        await route_update(update, context)


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entry point for the Telegram webhook.

    Returns 200 for every request — Telegram retries on any non-200 response,
    so we must swallow all errors here and log them to CloudWatch instead.
    """
    try:
        body_raw: str | bytes = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body_raw = base64.b64decode(body_raw)
        update_data: dict[str, Any] = json.loads(body_raw)
        asyncio.run(_process_update(update_data))
    except Exception:
        logger.exception("Unhandled exception in bot_handler")
    return {"statusCode": 200, "body": "ok"}
