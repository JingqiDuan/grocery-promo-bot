"""Claude vision — extract grocery deals from flyer/receipt photos."""

from __future__ import annotations

import base64
import json
import logging
import re
from typing import Any

import anthropic

from grocery_bot.config import settings

logger = logging.getLogger(__name__)

_MODEL = "claude-opus-4-6"

_EXTRACT_PROMPT = """\
Please look at this grocery flyer or receipt image and extract ALL visible deals and promotions.

Return a JSON array where each item has these fields:
- store_name: string (e.g. "Coles", "Woolworths", "ALDI") or null if not visible
- item_name: string (product name, required)
- description: string (any additional description) or null
- discount_type: "percentage" | "fixed" | "special_price" | "buy_x_get_y" | null
- discount_value: number (e.g. 20 for 20% off, 5 for $5 off) or null
- original_price: number or null
- sale_price: number or null
- unit_quantity: string (e.g. "per kg", "500g", "pack of 4") or null
- member_card_req: boolean (true if a loyalty/member card is required)
- stock_limited: boolean (true if "while stocks last" or similar)
- expiry_date: string in ISO 8601 format (YYYY-MM-DD) or null if not visible
- notes: string (any other relevant details) or null

请查看这张超市传单或收据图片，提取所有可见的优惠和促销信息。

Return ONLY a valid JSON array, no other text. Example:
[
  {
    "store_name": "Coles",
    "item_name": "Chicken Wings",
    "description": "Fresh, per kg",
    "discount_type": "special_price",
    "discount_value": null,
    "original_price": 12.99,
    "sale_price": 8.00,
    "unit_quantity": "per kg",
    "member_card_req": false,
    "stock_limited": false,
    "expiry_date": "2025-01-14",
    "notes": null
  }
]
"""


async def extract_deals_from_photo(
    image_bytes: bytes, language: str = "auto"
) -> list[dict[str, Any]]:
    """Extract grocery deals from a flyer/receipt photo using Claude vision.

    Args:
        image_bytes: Raw image bytes (JPEG, PNG, GIF, or WebP).
        language: User language hint ('en', 'zh', or 'auto').

    Returns:
        List of deal dicts. Empty list if no deals found or on parse error.
    """
    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    # Detect media type from magic bytes; default to JPEG.
    media_type = _detect_media_type(image_bytes)

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    try:
        response = await client.messages.create(
            model=_MODEL,
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": _EXTRACT_PROMPT,
                        },
                    ],
                }
            ],
        )
    except anthropic.APIError as exc:
        logger.error("Anthropic API error during vision extraction: %s", exc)
        return []

    # Extract text from response.
    text_blocks = [block for block in response.content if block.type == "text"]
    raw_text = "\n".join(block.text for block in text_blocks).strip()

    return _parse_deals_json(raw_text)


def _detect_media_type(image_bytes: bytes) -> str:
    """Detect image media type from magic bytes."""
    if image_bytes[:4] == b"\x89PNG":
        return "image/png"
    if image_bytes[:3] == b"GIF":
        return "image/gif"
    if image_bytes[:4] == b"RIFF" and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    # Default to JPEG.
    return "image/jpeg"


def _parse_deals_json(raw_text: str) -> list[dict[str, Any]]:
    """Parse JSON array from Claude's response, handling markdown code fences."""
    # Strip markdown code fences if present.
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()

    # Find the first '[' to '[' array.
    bracket_match = re.search(r"\[[\s\S]*\]", text)
    if bracket_match:
        text = bracket_match.group(0)

    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
        logger.warning("Vision response was not a JSON array: %s", type(data))
        return []
    except json.JSONDecodeError as exc:
        logger.warning("Failed to parse deals JSON: %s — raw: %.200s", exc, raw_text)
        return []


def format_deals_for_selection(deals: list[dict[str, Any]], language: str) -> str:
    """Format extracted deals as a numbered Telegram-ready string for user selection.

    Args:
        deals: List of deal dicts from extract_deals_from_photo.
        language: 'en', 'zh', or 'auto' (defaults to English).

    Returns:
        Formatted string with numbered deals for user to select from.
    """
    if not deals:
        if language == "zh":
            return "未找到任何优惠信息。"
        return "No deals found."

    lines: list[str] = []

    if language == "zh":
        lines.append("📋 *找到以下优惠，请回复您想保存的编号（如 1 3 5 或 全部）：*\n")
    else:
        lines.append(
            "📋 *Found the following deals. Reply with the numbers you want to save "
            "(e.g. 1 3 5 or all/全部):*\n"
        )

    for i, deal in enumerate(deals, start=1):
        item_name = deal.get("item_name") or "Unknown item"
        store_name = deal.get("store_name")
        sale_price = deal.get("sale_price")
        original_price = deal.get("original_price")
        discount_type = deal.get("discount_type")
        discount_value = deal.get("discount_value")
        unit_quantity = deal.get("unit_quantity")
        expiry_date = deal.get("expiry_date")
        member_card_req = deal.get("member_card_req", False)
        stock_limited = deal.get("stock_limited", False)

        # Build deal line.
        parts: list[str] = [f"*{i}.* 🛒 {item_name}"]
        if store_name:
            parts[0] += f" ({store_name})"

        price_str = _format_price(
            sale_price, original_price, discount_type, discount_value, unit_quantity
        )
        if price_str:
            parts.append(f"   💰 {price_str}")

        if expiry_date:
            if language == "zh":
                parts.append(f"   📅 到期：{expiry_date}")
            else:
                parts.append(f"   📅 Expires: {expiry_date}")

        badges: list[str] = []
        if member_card_req:
            badges.append("🏷 会员价" if language == "zh" else "🏷 Member price")
        if stock_limited:
            badges.append("⚡ 数量有限" if language == "zh" else "⚡ Limited stock")
        if badges:
            parts.append("   " + " · ".join(badges))

        lines.append("\n".join(parts))

    return "\n\n".join(lines)


def _format_price(
    sale_price: float | None,
    original_price: float | None,
    discount_type: str | None,
    discount_value: float | None,
    unit_quantity: str | None,
) -> str:
    """Build a human-readable price string from deal fields."""
    parts: list[str] = []

    if sale_price is not None:
        price_str = f"${sale_price:.2f}"
        if unit_quantity:
            price_str += f" {unit_quantity}"
        if original_price is not None:
            price_str += f" (was ${original_price:.2f})"
        parts.append(price_str)
    elif discount_type == "percentage" and discount_value is not None:
        parts.append(f"{discount_value:.0f}% off")
        if original_price is not None:
            parts.append(f"(was ${original_price:.2f})")
    elif discount_type == "fixed" and discount_value is not None:
        parts.append(f"${discount_value:.2f} off")
        if original_price is not None:
            parts.append(f"(was ${original_price:.2f})")
    elif original_price is not None:
        parts.append(f"${original_price:.2f}")

    return " ".join(parts)
