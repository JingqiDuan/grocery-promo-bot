"""Tests for Claude tool handler dispatcher."""

from __future__ import annotations

import datetime
from unittest.mock import MagicMock, patch

import pytest

from grocery_bot.claude.tool_handlers import handle_tool_call
from grocery_bot.database.models import CommunityPromotion, UserPromotion


USER_ID = 12345


# ---------------------------------------------------------------------------
# add_promotion
# ---------------------------------------------------------------------------

class TestAddPromotion:
    async def test_dispatches_and_returns_id(self) -> None:
        promo_row = UserPromotion(
            id=99, user_id=USER_ID, store_name="Coles", item_name="Chicken Wings"
        )
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.insert_promotion",
            return_value=99,
        ):
            result = await handle_tool_call(
                "add_promotion",
                {
                    "store_name": "Coles",
                    "item_name": "Chicken Wings",
                    "expiry_date": "2026-04-30",
                },
                USER_ID,
            )
        assert result["id"] == 99
        assert result["store_name"] == "Coles"
        assert result["item_name"] == "Chicken Wings"
        assert result["expiry_date"] == "2026-04-30"

    async def test_parses_iso_date_correctly(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.insert_promotion",
            return_value=1,
        ) as mock_insert:
            await handle_tool_call(
                "add_promotion",
                {
                    "store_name": "ALDI",
                    "item_name": "Milk",
                    "expiry_date": "2026-05-15",
                },
                USER_ID,
            )
            # The UserPromotion passed to insert_promotion should have the parsed date
            promo_arg: UserPromotion = mock_insert.call_args[0][1]
            assert promo_arg.expiry_date == datetime.date(2026, 5, 15)

    async def test_handles_invalid_expiry_date(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.insert_promotion",
            return_value=2,
        ) as mock_insert:
            result = await handle_tool_call(
                "add_promotion",
                {
                    "store_name": "Coles",
                    "item_name": "Bread",
                    "expiry_date": "not-a-date",
                },
                USER_ID,
            )
            promo_arg: UserPromotion = mock_insert.call_args[0][1]
            assert promo_arg.expiry_date is None
            assert result["expiry_date"] is None

    async def test_handles_missing_expiry_date(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.insert_promotion",
            return_value=3,
        ):
            result = await handle_tool_call(
                "add_promotion",
                {"store_name": "Woolworths", "item_name": "Eggs"},
                USER_ID,
            )
        assert result["expiry_date"] is None


# ---------------------------------------------------------------------------
# search_promotions
# ---------------------------------------------------------------------------

class TestSearchPromotions:
    async def test_dispatches_with_status_filter(self) -> None:
        mock_promos = [
            UserPromotion(id=1, user_id=USER_ID, store_name="Coles", item_name="Beef")
        ]
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.get_user_promotions",
            return_value=mock_promos,
        ) as mock_get:
            result = await handle_tool_call(
                "search_promotions", {"status": "active"}, USER_ID
            )
        mock_get.assert_called_once_with(USER_ID, {"status": "active"})
        assert len(result["promotions"]) == 1
        assert result["promotions"][0]["store_name"] == "Coles"

    async def test_passes_store_and_item_filters(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.get_user_promotions",
            return_value=[],
        ) as mock_get:
            await handle_tool_call(
                "search_promotions",
                {"status": "active", "store_name": "ALDI", "item_name": "Milk"},
                USER_ID,
            )
        mock_get.assert_called_once_with(
            USER_ID, {"status": "active", "store_name": "ALDI", "item_name": "Milk"}
        )

    async def test_returns_empty_list_when_no_results(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.get_user_promotions",
            return_value=[],
        ):
            result = await handle_tool_call("search_promotions", {}, USER_ID)
        assert result["promotions"] == []


# ---------------------------------------------------------------------------
# update_promotion_status
# ---------------------------------------------------------------------------

class TestUpdatePromotionStatus:
    async def test_calls_db_and_returns_success(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.update_promotion_status"
        ) as mock_update:
            result = await handle_tool_call(
                "update_promotion_status",
                {"promotion_id": 7, "status": "used"},
                USER_ID,
            )
        mock_update.assert_called_once_with(7, "used")
        assert result == {"success": True}


# ---------------------------------------------------------------------------
# get_expiring_soon
# ---------------------------------------------------------------------------

class TestGetExpiringSoon:
    async def test_filters_to_requesting_user(self) -> None:
        other_user_promo = UserPromotion(
            id=10, user_id=99999, store_name="IGA", item_name="Bread"
        )
        my_promo = UserPromotion(
            id=11, user_id=USER_ID, store_name="Coles", item_name="Chicken"
        )
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.get_expiring_promotions",
            return_value=[other_user_promo, my_promo],
        ):
            result = await handle_tool_call(
                "get_expiring_soon", {"days": 3}, USER_ID
            )
        assert len(result["promotions"]) == 1
        assert result["promotions"][0]["store_name"] == "Coles"

    async def test_default_days_is_3(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.promotions.get_expiring_promotions",
            return_value=[],
        ) as mock_get:
            await handle_tool_call("get_expiring_soon", {}, USER_ID)
        # days=3 → hours=72
        mock_get.assert_called_once_with(72)


# ---------------------------------------------------------------------------
# get_summary_stats
# ---------------------------------------------------------------------------

class TestGetSummaryStats:
    async def test_aggregates_by_status_and_store(self) -> None:
        mock_client = MagicMock()
        mock_query = MagicMock()
        mock_query.select.return_value = mock_query
        mock_query.eq.return_value = mock_query
        mock_query.execute.return_value = MagicMock(
            data=[
                {"status": "active", "store_name": "Coles"},
                {"status": "active", "store_name": "Coles"},
                {"status": "used", "store_name": "ALDI"},
            ]
        )
        mock_client.table.return_value = mock_query

        with patch("grocery_bot.claude.tool_handlers.get_supabase", return_value=mock_client):
            result = await handle_tool_call("get_summary_stats", {}, USER_ID)

        assert result["total"] == 3
        assert result["by_status"]["active"] == 2
        assert result["by_status"]["used"] == 1
        assert result["by_store"]["Coles"] == 2
        assert result["by_store"]["ALDI"] == 1


# ---------------------------------------------------------------------------
# search_community_promotions
# ---------------------------------------------------------------------------

class TestSearchCommunityPromotions:
    async def test_passes_filters_to_db(self) -> None:
        mock_promo = CommunityPromotion(
            id=5, store_name="Coles", item_name="Steak", source="scraper"
        )
        with patch(
            "grocery_bot.claude.tool_handlers.community.get_community_promotions",
            return_value=[mock_promo],
        ) as mock_get:
            result = await handle_tool_call(
                "search_community_promotions",
                {"store_name": "Coles", "source": "scraper"},
                USER_ID,
            )
        mock_get.assert_called_once_with({"store_name": "Coles", "source": "scraper"})
        assert len(result["promotions"]) == 1
        assert result["promotions"][0]["source"] == "scraper"

    async def test_returns_empty_when_no_results(self) -> None:
        with patch(
            "grocery_bot.claude.tool_handlers.community.get_community_promotions",
            return_value=[],
        ):
            result = await handle_tool_call(
                "search_community_promotions", {}, USER_ID
            )
        assert result["promotions"] == []


# ---------------------------------------------------------------------------
# Unknown tool
# ---------------------------------------------------------------------------

class TestUnknownTool:
    async def test_returns_error_for_unknown_tool(self) -> None:
        result = await handle_tool_call("nonexistent_tool", {}, USER_ID)
        assert "error" in result
        assert "nonexistent_tool" in result["error"]
