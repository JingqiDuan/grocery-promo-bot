"""Tests for Claude vision deal extraction."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grocery_bot.claude.vision import extract_deals_from_photo, format_deals_for_selection


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

SAMPLE_DEALS = [
    {
        "store_name": "Coles",
        "item_name": "Chicken Wings",
        "description": "Fresh, per kg",
        "discount_type": "special_price",
        "discount_value": None,
        "original_price": 12.99,
        "sale_price": 8.00,
        "unit_quantity": "per kg",
        "member_card_req": False,
        "stock_limited": False,
        "expiry_date": "2026-04-10",
        "notes": None,
    },
    {
        "store_name": "Woolworths",
        "item_name": "Beef Mince",
        "description": None,
        "discount_type": "percentage",
        "discount_value": 20,
        "original_price": 9.99,
        "sale_price": None,
        "unit_quantity": "500g",
        "member_card_req": True,
        "stock_limited": True,
        "expiry_date": None,
        "notes": "While stocks last",
    },
]

JPEG_MAGIC = b"\xff\xd8\xff\xe0" + b"\x00" * 100
PNG_MAGIC = b"\x89PNG" + b"\r\n\x1a\n" + b"\x00" * 100


def _make_anthropic_response(content_text: str) -> MagicMock:
    """Build a mock Anthropic response with a single text block."""
    block = MagicMock()
    block.type = "text"
    block.text = content_text
    response = MagicMock()
    response.content = [block]
    return response


# ---------------------------------------------------------------------------
# extract_deals_from_photo
# ---------------------------------------------------------------------------

class TestExtractDealsFromPhoto:
    async def test_returns_parsed_deals(self) -> None:
        json_str = json.dumps(SAMPLE_DEALS)
        mock_response = _make_anthropic_response(json_str)

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                result = await extract_deals_from_photo(JPEG_MAGIC)

        assert len(result) == 2
        assert result[0]["item_name"] == "Chicken Wings"
        assert result[1]["item_name"] == "Beef Mince"

    async def test_handles_markdown_code_fence(self) -> None:
        fenced = f"```json\n{json.dumps(SAMPLE_DEALS)}\n```"
        mock_response = _make_anthropic_response(fenced)

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                result = await extract_deals_from_photo(JPEG_MAGIC)

        assert len(result) == 2

    async def test_returns_empty_on_invalid_json(self) -> None:
        mock_response = _make_anthropic_response("not json at all")

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                result = await extract_deals_from_photo(JPEG_MAGIC)

        assert result == []

    async def test_returns_empty_on_api_error(self) -> None:
        import anthropic as anthropic_lib

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(
            side_effect=anthropic_lib.APIError(
                message="test error",
                request=MagicMock(),
                body=None,
            )
        )

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                result = await extract_deals_from_photo(JPEG_MAGIC)

        assert result == []

    async def test_detects_png_media_type(self) -> None:
        mock_response = _make_anthropic_response("[]")
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                await extract_deals_from_photo(PNG_MAGIC)

        call_kwargs = mock_client.messages.create.call_args
        messages = call_kwargs[1]["messages"]
        image_source = messages[0]["content"][0]["source"]
        assert image_source["media_type"] == "image/png"

    async def test_defaults_to_jpeg_media_type(self) -> None:
        mock_response = _make_anthropic_response("[]")
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        with patch("grocery_bot.claude.vision.anthropic.AsyncAnthropic", return_value=mock_client):
            with patch("grocery_bot.claude.vision.settings") as mock_settings:
                mock_settings.ANTHROPIC_API_KEY = "test-key"
                await extract_deals_from_photo(JPEG_MAGIC)

        call_kwargs = mock_client.messages.create.call_args
        messages = call_kwargs[1]["messages"]
        image_source = messages[0]["content"][0]["source"]
        assert image_source["media_type"] == "image/jpeg"


# ---------------------------------------------------------------------------
# format_deals_for_selection
# ---------------------------------------------------------------------------

class TestFormatDealsForSelection:
    def test_numbered_list_english(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "1." in output
        assert "2." in output
        assert "Chicken Wings" in output
        assert "Beef Mince" in output

    def test_numbered_list_chinese(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="zh")
        assert "1." in output
        assert "2." in output
        # Chinese header should be present
        assert "全部" in output

    def test_english_header_present(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "all" in output.lower() or "全部" in output

    def test_price_shown_for_sale_price(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "$8.00" in output

    def test_percentage_discount_shown(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "20%" in output

    def test_expiry_date_shown(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "2026-04-10" in output

    def test_member_card_badge_shown(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "Member price" in output

    def test_stock_limited_badge_shown(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "Limited stock" in output

    def test_member_card_badge_chinese(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="zh")
        assert "会员价" in output

    def test_stock_limited_badge_chinese(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="zh")
        assert "数量有限" in output

    def test_empty_deals_english(self) -> None:
        output = format_deals_for_selection([], language="en")
        assert "No deals found" in output

    def test_empty_deals_chinese(self) -> None:
        output = format_deals_for_selection([], language="zh")
        assert "未找到" in output

    def test_store_name_shown(self) -> None:
        output = format_deals_for_selection(SAMPLE_DEALS, language="en")
        assert "Coles" in output
        assert "Woolworths" in output
