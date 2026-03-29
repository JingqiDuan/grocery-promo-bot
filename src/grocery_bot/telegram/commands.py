from __future__ import annotations

import telegram
from telegram.ext import ContextTypes


async def handle_command(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Dispatch Telegram commands. Implemented in S09."""
    pass
