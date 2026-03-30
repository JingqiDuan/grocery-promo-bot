"""Tests for Telegram rate limiter."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from grocery_bot.telegram.rate_limiter import check_rate_limit

REGULAR_USER_ID = 12345
ADMIN_USER_ID = 999999


class TestCheckRateLimit:
    async def test_returns_true_when_under_limit(
        self, settings_override: object
    ) -> None:
        with patch(
            "grocery_bot.telegram.rate_limiter.increment_msg_count",
            return_value=True,
        ) as mock_inc:
            result = await check_rate_limit(REGULAR_USER_ID)
        mock_inc.assert_called_once_with(REGULAR_USER_ID)
        assert result is True

    async def test_returns_false_when_at_limit(
        self, settings_override: object
    ) -> None:
        with patch(
            "grocery_bot.telegram.rate_limiter.increment_msg_count",
            return_value=False,
        ) as mock_inc:
            result = await check_rate_limit(REGULAR_USER_ID)
        mock_inc.assert_called_once_with(REGULAR_USER_ID)
        assert result is False

    async def test_admin_always_allowed(self, settings_override: object) -> None:
        """Admin ID should bypass the rate limit without calling increment_msg_count."""
        with patch(
            "grocery_bot.telegram.rate_limiter.increment_msg_count",
        ) as mock_inc:
            result = await check_rate_limit(ADMIN_USER_ID)
        mock_inc.assert_not_called()
        assert result is True

    async def test_delegates_to_increment_msg_count(
        self, settings_override: object
    ) -> None:
        """Rate limiter should delegate to increment_msg_count for non-admin users."""
        for return_value in (True, False):
            with patch(
                "grocery_bot.telegram.rate_limiter.increment_msg_count",
                return_value=return_value,
            ) as mock_inc:
                result = await check_rate_limit(REGULAR_USER_ID)
            assert result is return_value
            mock_inc.assert_called_once_with(REGULAR_USER_ID)
