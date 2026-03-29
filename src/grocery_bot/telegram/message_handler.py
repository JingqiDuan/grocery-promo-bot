from __future__ import annotations

import telegram
from telegram.ext import ContextTypes


async def handle_message(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Handle free-text messages and photos. Implemented in S10."""
    pass
