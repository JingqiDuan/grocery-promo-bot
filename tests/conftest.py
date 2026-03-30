"""Shared pytest fixtures for the grocery-promo-bot test suite."""

from __future__ import annotations

import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grocery_bot.config import Settings


@pytest.fixture
def settings_override(monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Return a Settings instance with safe test values and patch the module-level singleton."""
    test_settings = Settings(
        ANTHROPIC_API_KEY="test-anthropic-key",
        TELEGRAM_BOT_TOKEN="123456:test-token",
        TELEGRAM_ADMIN_ID=999999,
        TELEGRAM_COMMUNITY_CHANNEL="@test_channel",
        SUPABASE_URL="https://test.supabase.co",
        SUPABASE_KEY="test-supabase-key",
        CRON_SECRET="test-cron-secret",
        DAILY_MSG_LIMIT=30,
        FLAG_THRESHOLD=3,
    )
    monkeypatch.setattr("grocery_bot.config.settings", test_settings)
    monkeypatch.setattr("grocery_bot.telegram.rate_limiter.settings", test_settings)
    monkeypatch.setattr("grocery_bot.reminders.checker.settings", test_settings)
    return test_settings


@pytest.fixture
def mock_supabase() -> MagicMock:
    """Return a MagicMock that mimics the supabase Client interface."""
    client = MagicMock()

    # Default chainable query builder that returns itself
    query = MagicMock()
    query.select.return_value = query
    query.insert.return_value = query
    query.update.return_value = query
    query.upsert.return_value = query
    query.delete.return_value = query
    query.eq.return_value = query
    query.neq.return_value = query
    query.lt.return_value = query
    query.lte.return_value = query
    query.gte.return_value = query
    query.ilike.return_value = query
    query.order.return_value = query
    query.single.return_value = query
    query.maybe_single.return_value = query
    query.execute.return_value = MagicMock(data=[])

    client.table.return_value = query
    return client


@pytest.fixture
def mock_anthropic() -> MagicMock:
    """Return a MagicMock for anthropic.AsyncAnthropic."""
    client = MagicMock()
    client.messages = MagicMock()
    client.messages.create = AsyncMock()
    return client


@pytest.fixture
def mock_telegram_bot() -> MagicMock:
    """Return a MagicMock for telegram.Bot."""
    bot = MagicMock()
    bot.send_message = AsyncMock()
    bot.get_file = AsyncMock()
    bot.__aenter__ = AsyncMock(return_value=bot)
    bot.__aexit__ = AsyncMock(return_value=False)
    return bot


def make_user_promo(
    id: int = 1,
    user_id: int = 12345,
    store_name: str = "Coles",
    item_name: str = "Chicken Wings",
    expiry_date: datetime.date | None = None,
    status: str = "active",
    reminder_sent: int = 0,
    sale_price: float | None = 8.0,
) -> dict[str, Any]:
    """Helper to build a user_promotions row dict."""
    if expiry_date is None:
        expiry_date = datetime.date.today() + datetime.timedelta(hours=12)
    return {
        "id": id,
        "user_id": user_id,
        "store_name": store_name,
        "item_name": item_name,
        "description": None,
        "discount_type": "special_price",
        "discount_value": None,
        "original_price": 12.99,
        "sale_price": sale_price,
        "unit_quantity": "per kg",
        "member_card_req": False,
        "stock_limited": False,
        "expiry_date": expiry_date.isoformat() if expiry_date else None,
        "status": status,
        "reminder_sent": reminder_sent,
        "source": "manual",
        "notes": None,
        "created_at": None,
        "updated_at": None,
    }
