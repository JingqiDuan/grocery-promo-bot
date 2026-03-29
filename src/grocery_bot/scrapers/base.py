from __future__ import annotations

import asyncio
import datetime
import logging
from abc import ABC, abstractmethod
from typing import Any

import telegram

from grocery_bot.config import settings
from grocery_bot.database.client import get_supabase
from grocery_bot.database.community import upsert_scraped_deals

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all grocery deal scrapers."""

    name: str = "base"
    store_name: str = "Unknown"

    @abstractmethod
    async def fetch_deals(self) -> list[dict[str, Any]]:
        """Fetch deals from the source. Return a list of deal dicts."""
        ...

    async def run(self) -> dict[str, Any]:
        """Run the scraper: fetch deals, upsert to DB, log to scraper_runs.

        Returns a result dict with status and deals_found count.
        On failure, logs to scraper_runs and sends an admin DM.
        """
        client = get_supabase()
        started_at = datetime.datetime.utcnow().isoformat()

        try:
            deals = await self.fetch_deals()
            upsert_scraped_deals(deals, self.name)

            # Log success to scraper_runs
            client.table("scraper_runs").insert(
                {
                    "scraper_name": self.name,
                    "status": "success",
                    "deals_found": len(deals),
                    "error_message": None,
                    "started_at": started_at,
                    "finished_at": datetime.datetime.utcnow().isoformat(),
                }
            ).execute()

            logger.info("%s scraper completed: %d deals found", self.name, len(deals))
            return {"status": "success", "deals_found": len(deals)}

        except Exception as exc:
            error_msg = str(exc)
            logger.exception("%s scraper failed", self.name)

            # Log failure to scraper_runs
            try:
                client.table("scraper_runs").insert(
                    {
                        "scraper_name": self.name,
                        "status": "failed",
                        "deals_found": 0,
                        "error_message": error_msg[:2000],
                        "started_at": started_at,
                        "finished_at": datetime.datetime.utcnow().isoformat(),
                    }
                ).execute()
            except Exception:
                logger.exception("Failed to log scraper failure to DB")

            # Notify admin via Telegram DM
            if settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_ADMIN_ID:
                try:
                    async with telegram.Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
                        await bot.send_message(
                            chat_id=settings.TELEGRAM_ADMIN_ID,
                            text=(
                                f"⚠️ Scraper '{self.name}' failed:\n"
                                f"<code>{error_msg[:1000]}</code>"
                            ),
                            parse_mode="HTML",
                        )
                except Exception:
                    logger.exception("Failed to send admin DM for scraper failure")

            return {"status": "failed", "error": error_msg}
