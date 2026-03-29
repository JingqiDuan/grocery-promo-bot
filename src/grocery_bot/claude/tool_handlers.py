"""Dispatcher for Claude tool calls — maps tool names to database operations."""

from __future__ import annotations

import datetime
from typing import Any

from grocery_bot.database import community, promotions
from grocery_bot.database.client import get_supabase
from grocery_bot.database.models import UserPromotion


async def handle_tool_call(
    tool_name: str, tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Dispatch a Claude tool call to the appropriate handler and return a JSON-serialisable dict."""
    handlers = {
        "add_promotion": _handle_add_promotion,
        "search_promotions": _handle_search_promotions,
        "update_promotion_status": _handle_update_promotion_status,
        "get_expiring_soon": _handle_get_expiring_soon,
        "get_summary_stats": _handle_get_summary_stats,
        "search_community_promotions": _handle_search_community_promotions,
    }
    handler = handlers.get(tool_name)
    if handler is None:
        return {"error": f"Unknown tool: {tool_name}"}
    return await handler(tool_input, user_id)


async def _handle_add_promotion(tool_input: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Parse and insert a new promotion for the user."""
    expiry_date: datetime.date | None = None
    raw_expiry = tool_input.get("expiry_date")
    if raw_expiry:
        try:
            expiry_date = datetime.date.fromisoformat(raw_expiry)
        except (ValueError, TypeError):
            expiry_date = None

    promo = UserPromotion(
        user_id=user_id,
        store_name=tool_input["store_name"],
        item_name=tool_input["item_name"],
        description=tool_input.get("description"),
        discount_type=tool_input.get("discount_type"),
        discount_value=tool_input.get("discount_value"),
        original_price=tool_input.get("original_price"),
        sale_price=tool_input.get("sale_price"),
        unit_quantity=tool_input.get("unit_quantity"),
        member_card_req=tool_input.get("member_card_req", False),
        stock_limited=tool_input.get("stock_limited", False),
        expiry_date=expiry_date,
        notes=tool_input.get("notes"),
    )
    promo_id = promotions.insert_promotion(user_id, promo)
    return {
        "id": promo_id,
        "store_name": promo.store_name,
        "item_name": promo.item_name,
        "expiry_date": expiry_date.isoformat() if expiry_date else None,
    }


async def _handle_search_promotions(
    tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Search the user's saved promotions."""
    filters: dict[str, Any] = {}
    if "status" in tool_input:
        filters["status"] = tool_input["status"]
    if "store_name" in tool_input:
        filters["store_name"] = tool_input["store_name"]
    if "item_name" in tool_input:
        filters["item_name"] = tool_input["item_name"]

    results = promotions.get_user_promotions(user_id, filters)
    return {
        "promotions": [
            {
                "id": p.id,
                "store_name": p.store_name,
                "item_name": p.item_name,
                "discount_type": p.discount_type,
                "discount_value": p.discount_value,
                "sale_price": p.sale_price,
                "unit_quantity": p.unit_quantity,
                "member_card_req": p.member_card_req,
                "stock_limited": p.stock_limited,
                "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
                "status": p.status,
            }
            for p in results
        ]
    }


async def _handle_update_promotion_status(
    tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Update the status of a promotion."""
    promotions.update_promotion_status(tool_input["promotion_id"], tool_input["status"])
    return {"success": True}


async def _handle_get_expiring_soon(
    tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Return active promotions expiring within the given number of days."""
    days = tool_input.get("days", 3)
    hours = days * 24
    results = promotions.get_expiring_promotions(hours)
    # Filter to this user's promotions only
    user_results = [p for p in results if p.user_id == user_id]
    return {
        "promotions": [
            {
                "id": p.id,
                "store_name": p.store_name,
                "item_name": p.item_name,
                "sale_price": p.sale_price,
                "unit_quantity": p.unit_quantity,
                "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
                "status": p.status,
            }
            for p in user_results
        ]
    }


async def _handle_get_summary_stats(
    tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Return summary counts grouped by store and status for the user."""
    client = get_supabase()
    result = (
        client.table("user_promotions")
        .select("store_name, status")
        .eq("user_id", user_id)
        .execute()
    )

    # Aggregate in Python (Supabase JS SDK has group-by; supabase-py does not)
    by_status: dict[str, int] = {}
    by_store: dict[str, int] = {}
    for row in result.data:
        status = row["status"]
        store = row["store_name"]
        by_status[status] = by_status.get(status, 0) + 1
        by_store[store] = by_store.get(store, 0) + 1

    return {
        "total": len(result.data),
        "by_status": by_status,
        "by_store": by_store,
    }


async def _handle_search_community_promotions(
    tool_input: dict[str, Any], user_id: int
) -> dict[str, Any]:
    """Search community-shared promotions."""
    filters: dict[str, Any] = {}
    if "store_name" in tool_input:
        filters["store_name"] = tool_input["store_name"]
    if "item_name" in tool_input:
        filters["item_name"] = tool_input["item_name"]
    if "source" in tool_input:
        filters["source"] = tool_input["source"]

    results = community.get_community_promotions(filters)
    return {
        "promotions": [
            {
                "id": p.id,
                "store_name": p.store_name,
                "item_name": p.item_name,
                "discount_type": p.discount_type,
                "discount_value": p.discount_value,
                "sale_price": p.sale_price,
                "unit_quantity": p.unit_quantity,
                "member_card_req": p.member_card_req,
                "stock_limited": p.stock_limited,
                "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
                "source": p.source,
                "upvote_count": p.upvote_count,
                "flag_count": p.flag_count,
            }
            for p in results
        ]
    }
