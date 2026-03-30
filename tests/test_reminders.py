"""Tests for reminder checker logic."""

from __future__ import annotations

import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grocery_bot.database.models import UserPromotion, UserRow
from grocery_bot.reminders.checker import check_and_send_reminders


# Fixed "now" values for deterministic tests.
# MOCK_NOW_24H: 2 AM UTC → a promo expiring in 20h lands at 10 PM today;
#   hours_remaining = combine(today, 23:59:59) – 02:00 ≈ 22h  (>1, ≤24) → REMINDER_24H
# MOCK_NOW_1H:  23:05 UTC → a promo expiring in 0.5h lands at 23:35 today;
#   hours_remaining = combine(today, 23:59:59) – 23:05 ≈ 0.9h  (≤1)     → REMINDER_1H
MOCK_NOW_24H = datetime.datetime(2026, 4, 1, 2, 0, 0)
MOCK_NOW_1H = datetime.datetime(2026, 4, 1, 23, 5, 0)


def _make_promo(
    id: int,
    user_id: int,
    reminder_sent: int,
    hours_from_now: float,
    now_dt: datetime.datetime | None = None,
) -> UserPromotion:
    """Helper — creates a UserPromotion expiring `hours_from_now` hours after `now_dt`."""
    if now_dt is None:
        now_dt = datetime.datetime.utcnow()
    expiry_dt = now_dt + datetime.timedelta(hours=hours_from_now)
    expiry_date = expiry_dt.date()
    return UserPromotion(
        id=id,
        user_id=user_id,
        store_name="Coles",
        item_name="Chicken Wings",
        expiry_date=expiry_date,
        status="active",
        reminder_sent=reminder_sent,
        sale_price=8.0,
    )


def _make_user(telegram_id: int, language: str = "en") -> UserRow:
    return UserRow(telegram_id=telegram_id, username="tester", language=language)


class TestCheckAndSendReminders:
    async def test_sends_24h_reminder(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        promo = _make_promo(id=1, user_id=111, reminder_sent=0, hours_from_now=20, now_dt=MOCK_NOW_24H)
        user = _make_user(111, "en")

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=user):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_24H)

        mock_telegram_bot.send_message.assert_called_once()
        call_kwargs = mock_telegram_bot.send_message.call_args[1]
        assert call_kwargs["chat_id"] == 111
        assert "Coles" in call_kwargs["text"]
        assert "Chicken Wings" in call_kwargs["text"]
        # Bitmask should be set to 1 (24h bit)
        mock_set.assert_called_once_with(1, 1)

    async def test_sends_1h_reminder(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        # Already sent 24h reminder (bitmask=1), now within 1h window
        promo = _make_promo(id=2, user_id=222, reminder_sent=1, hours_from_now=0.5, now_dt=MOCK_NOW_1H)
        user = _make_user(222, "en")

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=user):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_1H)

        mock_telegram_bot.send_message.assert_called_once()
        # Bitmask should be set to 3 (both bits: 1 | 2)
        mock_set.assert_called_once_with(2, 3)

    async def test_does_not_resend_24h_reminder(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        # Bitmask bit 0 already set — 24h reminder was sent
        promo = _make_promo(id=3, user_id=333, reminder_sent=1, hours_from_now=20, now_dt=MOCK_NOW_24H)

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=_make_user(333)):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_24H)

        mock_telegram_bot.send_message.assert_not_called()
        mock_set.assert_not_called()

    async def test_does_not_resend_1h_reminder(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        # Bitmask bits 0+1 already set — both reminders sent
        promo = _make_promo(id=4, user_id=444, reminder_sent=3, hours_from_now=0.3, now_dt=MOCK_NOW_1H)

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=_make_user(444)):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_1H)

        mock_telegram_bot.send_message.assert_not_called()
        mock_set.assert_not_called()

    async def test_calls_mark_expired_promotions(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[]):
                with patch(
                    "grocery_bot.reminders.checker.mark_expired_promotions"
                ) as mock_mark:
                    await check_and_send_reminders(now=MOCK_NOW_24H)

        mock_mark.assert_called_once()

    async def test_bitmask_not_updated_on_telegram_error(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        import telegram.error

        promo = _make_promo(id=5, user_id=555, reminder_sent=0, hours_from_now=20, now_dt=MOCK_NOW_24H)
        mock_telegram_bot.send_message = AsyncMock(
            side_effect=telegram.error.TelegramError("network error")
        )
        user = _make_user(555, "en")

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=user):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_24H)

        # Bitmask should NOT be updated because send failed
        mock_set.assert_not_called()

    async def test_skips_promo_with_no_expiry(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        promo = UserPromotion(
            id=6, user_id=666, store_name="ALDI", item_name="Bread", expiry_date=None
        )

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.set_reminder_sent") as mock_set:
                    with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                        await check_and_send_reminders(now=MOCK_NOW_24H)

        mock_telegram_bot.send_message.assert_not_called()
        mock_set.assert_not_called()

    async def test_uses_user_language_for_message(
        self, settings_override: object, mock_telegram_bot: MagicMock
    ) -> None:
        promo = _make_promo(id=7, user_id=777, reminder_sent=0, hours_from_now=20, now_dt=MOCK_NOW_24H)
        zh_user = _make_user(777, "zh")

        with patch("grocery_bot.reminders.checker.telegram.Bot", return_value=mock_telegram_bot):
            with patch("grocery_bot.reminders.checker.get_expiring_promotions", return_value=[promo]):
                with patch("grocery_bot.reminders.checker.get_user", return_value=zh_user):
                    with patch("grocery_bot.reminders.checker.set_reminder_sent"):
                        with patch("grocery_bot.reminders.checker.mark_expired_promotions"):
                            await check_and_send_reminders(now=MOCK_NOW_24H)

        # Should have sent a message
        mock_telegram_bot.send_message.assert_called_once()
        call_kwargs = mock_telegram_bot.send_message.call_args[1]
        # Chinese reminder text should contain Chinese characters
        assert any(
            "\u4e00" <= ch <= "\u9fff" for ch in call_kwargs["text"]
        ), "Expected Chinese characters in reminder text"
