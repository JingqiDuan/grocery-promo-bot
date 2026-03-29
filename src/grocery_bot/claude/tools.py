"""Claude tool definitions for the grocery promotion bot."""

from __future__ import annotations

from typing import Any

TOOLS: list[dict[str, Any]] = [
    {
        "name": "add_promotion",
        "description": (
            "Save a grocery promotion or deal for the user. "
            "Use this when the user mentions a deal, sale, or discount they want to track."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "store_name": {
                    "type": "string",
                    "description": "Name of the grocery store (e.g. 'Coles', 'Woolworths', 'ALDI')",
                },
                "item_name": {
                    "type": "string",
                    "description": "Name of the product or item on sale",
                },
                "description": {
                    "type": "string",
                    "description": "Optional additional description of the deal",
                },
                "discount_type": {
                    "type": "string",
                    "enum": ["percent_off", "fixed_price", "buy_x_get_y", "half_price", "other"],
                    "description": "Type of discount",
                },
                "discount_value": {
                    "type": "number",
                    "description": "Numeric discount value (e.g. 20 for 20% off, 8.0 for $8/kg)",
                },
                "original_price": {
                    "type": "number",
                    "description": "Original price before discount in AUD",
                },
                "sale_price": {
                    "type": "number",
                    "description": "Sale price in AUD",
                },
                "unit_quantity": {
                    "type": "string",
                    "description": "Unit or quantity (e.g. '1kg', '500g', 'each', '2 for $5')",
                },
                "member_card_req": {
                    "type": "boolean",
                    "description": "True if a loyalty card (e.g. Everyday Rewards, Flybuys) is required",
                },
                "stock_limited": {
                    "type": "boolean",
                    "description": "True if the deal has limited stock",
                },
                "expiry_date": {
                    "type": "string",
                    "description": "Expiry date in ISO 8601 format (YYYY-MM-DD), or null if unknown",
                },
                "notes": {
                    "type": "string",
                    "description": "Any additional notes about the deal",
                },
            },
            "required": ["store_name", "item_name"],
        },
    },
    {
        "name": "search_promotions",
        "description": (
            "Search the user's saved grocery promotions. "
            "Use this to list, find, or check deals the user has already saved."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["active", "used", "expired"],
                    "description": "Filter by promotion status. Defaults to 'active' if not specified.",
                },
                "store_name": {
                    "type": "string",
                    "description": "Filter by store name (partial match)",
                },
                "item_name": {
                    "type": "string",
                    "description": "Filter by item name (partial match)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "update_promotion_status",
        "description": (
            "Update the status of a saved promotion. "
            "Use this when the user says they used a deal, want to mark it expired, or reactivate it."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "promotion_id": {
                    "type": "integer",
                    "description": "The ID of the promotion to update",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "used", "expired"],
                    "description": "New status for the promotion",
                },
            },
            "required": ["promotion_id", "status"],
        },
    },
    {
        "name": "get_expiring_soon",
        "description": (
            "Get promotions that are expiring soon. "
            "Use this when the user asks what deals are about to expire or wants a reminder."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "description": "Number of days to look ahead (default 3)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_summary_stats",
        "description": (
            "Get a summary of the user's saved promotions grouped by store and status. "
            "Use this when the user asks for an overview or statistics about their deals."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "search_community_promotions",
        "description": (
            "Search the community-shared grocery promotions. "
            "Use this when the user asks about deals shared by others or wants to see what's popular."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "store_name": {
                    "type": "string",
                    "description": "Filter by store name (partial match)",
                },
                "item_name": {
                    "type": "string",
                    "description": "Filter by item name (partial match)",
                },
                "source": {
                    "type": "string",
                    "enum": ["user", "scraper"],
                    "description": "Filter by source of the deal",
                },
            },
            "required": [],
        },
    },
]
