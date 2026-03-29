from __future__ import annotations

import telegram
from telegram.ext import ContextTypes

from grocery_bot.database.users import (
    create_user,
    get_user,
    update_user_status,
    validate_invite_code,
)
from grocery_bot.i18n import get_string
from grocery_bot.telegram.commands import handle_command
from grocery_bot.telegram.message_handler import handle_callback_query, handle_message
from grocery_bot.telegram.rate_limiter import check_rate_limit


async def route_update(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Single entry point for all Telegram updates.

    Handles access control, rate limiting, and dispatches to commands or
    message_handler based on message type.
    """
    # Callback query (inline keyboard button press) — no access gate needed.
    if update.callback_query and update.effective_user:
        await handle_callback_query(update, context)
        return

    if not update.message or not update.effective_user:
        return

    telegram_id: int = update.effective_user.id
    username: str | None = update.effective_user.username

    user = get_user(telegram_id)

    # --- New user ---
    if user is None:
        create_user(telegram_id, username)
        await update.message.reply_text(get_string("WELCOME_NEW", "auto"))
        return

    lang: str = user.language or "auto"

    # --- Banned ---
    if user.status == "banned":
        return

    # --- Pending ---
    if user.status == "pending":
        text = (update.message.text or "").strip()
        # Allow invite code submission from pending users
        if text and not text.startswith("/"):
            if validate_invite_code(text):
                update_user_status(telegram_id, "active")
                await update.message.reply_text(get_string("CODE_ACCEPTED", lang))
                return
        await update.message.reply_text(get_string("PENDING_ACCESS", lang))
        return

    # --- Active user: check rate limit ---
    if not await check_rate_limit(telegram_id):
        await update.message.reply_text(get_string("RATE_LIMITED", lang))
        return

    # --- Route to command or message handler ---
    text = update.message.text or ""
    if text.startswith("/"):
        await handle_command(update, context)
    else:
        await handle_message(update, context)


def get_user_language(telegram_id: int) -> str:
    """Return the stored language preference for a user ('auto', 'en', or 'zh')."""
    user = get_user(telegram_id)
    if user is None:
        return "auto"
    return user.language or "auto"
