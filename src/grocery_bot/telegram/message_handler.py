"""Telegram message handler — free text and photos."""

from __future__ import annotations

import datetime
import logging
from typing import Any

import telegram
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from grocery_bot.claude.client import GroceryBotClient
from grocery_bot.claude.vision import extract_deals_from_photo, format_deals_for_selection
from grocery_bot.config import settings
from grocery_bot.database import community as community_db
from grocery_bot.database.client import get_supabase
from grocery_bot.database.flags import AlreadyFlaggedError, flag_promotion
from grocery_bot.database.models import UserPromotion
from grocery_bot.database.promotions import insert_promotion
from grocery_bot.database.users import update_user_language
from grocery_bot.i18n import get_string
from grocery_bot.i18n.detector import detect_language
from grocery_bot.telegram.router import get_user_language

logger = logging.getLogger(__name__)

# Module-level GroceryBotClient singleton.
_bot_client = GroceryBotClient()


async def handle_message(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Handle free-text messages and photos."""
    if not update.message or not update.effective_user:
        return

    telegram_id = update.effective_user.id
    lang = get_user_language(telegram_id)
    user_data = context.user_data  # type: ignore[index]

    # --- Photo upload ---
    if update.message.photo and user_data.get("awaiting_photo"):
        await _handle_photo_upload(update, context, telegram_id, lang)
        return

    # --- Photo selection ---
    if user_data.get("awaiting_photo_selection") and update.message.text:
        await _handle_photo_selection(update, context, telegram_id, lang)
        return

    # --- Free text ---
    text = (update.message.text or "").strip()
    if not text:
        return

    effective_lang = lang
    if lang == "auto":
        effective_lang = detect_language(text)

    try:
        reply = await _bot_client.chat(telegram_id, text, effective_lang)
    except Exception as exc:
        logger.error("GroceryBotClient.chat error: %s", exc)
        reply = get_string("ERROR_GENERIC", effective_lang)

    user_data.pop("awaiting_deal", None)
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _handle_photo_upload(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    telegram_id: int,
    lang: str,
) -> None:
    """Download the uploaded photo and extract deals via Claude vision."""
    user_data = context.user_data  # type: ignore[index]
    user_data.pop("awaiting_photo", None)

    # Highest-res photo is the last entry.
    photo_size = update.message.photo[-1]  # type: ignore[union-attr]
    photo_file = await photo_size.get_file()
    image_bytes = bytes(await photo_file.download_as_bytearray())

    deals = await extract_deals_from_photo(image_bytes, lang)

    if not deals:
        await update.message.reply_text(get_string("NO_DEALS_FOUND", lang))  # type: ignore[union-attr]
        return

    user_data["pending_photo_deals"] = deals
    user_data["awaiting_photo_selection"] = True

    reply = format_deals_for_selection(deals, lang)
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _handle_photo_selection(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    telegram_id: int,
    lang: str,
) -> None:
    """Save user-selected deals from the pending photo extraction."""
    user_data = context.user_data  # type: ignore[index]
    text = (update.message.text or "").strip().lower()  # type: ignore[union-attr]
    deals: list[dict[str, Any]] = user_data.get("pending_photo_deals", [])

    if text in ("all", "全部"):
        selected = deals
    else:
        selected_indices: list[int] = []
        for token in text.split():
            try:
                idx = int(token)
                if 1 <= idx <= len(deals):
                    selected_indices.append(idx - 1)
            except ValueError:
                pass
        selected = [deals[i] for i in selected_indices]

    saved = 0
    for deal in selected:
        promo = _deal_dict_to_user_promotion(deal, telegram_id)
        try:
            insert_promotion(telegram_id, promo)
            saved += 1
        except Exception as exc:
            logger.warning("Failed to insert promotion from photo: %s", exc)

    user_data.pop("pending_photo_deals", None)
    user_data.pop("awaiting_photo_selection", None)

    if saved == 0:
        msg = "No deals saved." if lang != "zh" else "未保存任何特价。"
    elif lang == "zh":
        msg = f"已保存 {saved} 条特价。✅"
    else:
        msg = f"Saved {saved} deal{'s' if saved != 1 else ''}. ✅"

    await update.message.reply_text(msg)  # type: ignore[union-attr]


def _deal_dict_to_user_promotion(deal: dict[str, Any], user_id: int) -> UserPromotion:
    """Convert a vision-extracted deal dict to a UserPromotion model."""
    expiry_date: datetime.date | None = None
    raw_expiry = deal.get("expiry_date")
    if raw_expiry:
        try:
            expiry_date = datetime.date.fromisoformat(str(raw_expiry))
        except ValueError:
            pass

    return UserPromotion(
        user_id=user_id,
        store_name=deal.get("store_name") or "Unknown",
        item_name=deal.get("item_name") or "Unknown",
        description=deal.get("description"),
        discount_type=deal.get("discount_type"),
        discount_value=deal.get("discount_value"),
        original_price=deal.get("original_price"),
        sale_price=deal.get("sale_price"),
        unit_quantity=deal.get("unit_quantity"),
        member_card_req=bool(deal.get("member_card_req", False)),
        stock_limited=bool(deal.get("stock_limited", False)),
        expiry_date=expiry_date,
        status="active",
        source="photo",
        notes=deal.get("notes"),
    )


async def handle_callback_query(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Handle inline keyboard callbacks for upvote, flag, and language settings."""
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return

    telegram_id = update.effective_user.id
    lang = get_user_language(telegram_id)
    data = query.data

    if data.startswith("upvote:"):
        await _handle_upvote(query, lang, data)
    elif data.startswith("flag:"):
        await _handle_flag(query, context, telegram_id, lang, data)
    elif data.startswith("lang:"):
        await _handle_lang_setting(query, telegram_id, lang, data)
    else:
        await query.answer()


async def _handle_upvote(
    query: telegram.CallbackQuery,
    lang: str,
    data: str,
) -> None:
    """Increment upvote_count for a community promotion."""
    try:
        community_id = int(data.split(":", 1)[1])
    except (ValueError, IndexError):
        await query.answer()
        return

    client = get_supabase()
    result = (
        client.table("community_promotions")
        .select("upvote_count")
        .eq("id", community_id)
        .single()
        .execute()
    )
    if not result.data:
        await query.answer()
        return

    new_count = result.data["upvote_count"] + 1
    client.table("community_promotions").update({"upvote_count": new_count}).eq(
        "id", community_id
    ).execute()

    toast = f"👍 Upvoted! ({new_count})" if lang != "zh" else f"👍 已点赞！({new_count})"
    await query.answer(toast)


async def _handle_flag(
    query: telegram.CallbackQuery,
    context: ContextTypes.DEFAULT_TYPE,
    telegram_id: int,
    lang: str,
    data: str,
) -> None:
    """Flag a community promotion; auto-remove if FLAG_THRESHOLD exceeded."""
    try:
        community_id = int(data.split(":", 1)[1])
    except (ValueError, IndexError):
        await query.answer()
        return

    try:
        new_flag_count = flag_promotion(community_id, telegram_id)
    except AlreadyFlaggedError:
        already = "You already flagged this." if lang != "zh" else "您已举报过此特价。"
        await query.answer(already, show_alert=True)
        return
    except Exception as exc:
        logger.error("Flag error for community_id=%s: %s", community_id, exc)
        await query.answer(get_string("ERROR_GENERIC", lang), show_alert=True)
        return

    await query.answer(get_string("FLAG_RECORDED", lang))

    if new_flag_count >= settings.FLAG_THRESHOLD:
        # Fetch telegram_msg_id before deletion.
        client = get_supabase()
        result = (
            client.table("community_promotions")
            .select("telegram_msg_id")
            .eq("id", community_id)
            .maybe_single()
            .execute()
        )
        telegram_msg_id: int | None = None
        if result.data:
            telegram_msg_id = result.data.get("telegram_msg_id")

        community_db.remove_community_promotion(community_id)

        # Edit the channel post to show a removal notice.
        if telegram_msg_id and settings.TELEGRAM_COMMUNITY_CHANNEL:
            flagged_text = (
                "⚠️ This deal has been flagged by the community and removed."
                if lang != "zh"
                else "⚠️ 该特价已被社区举报并删除。"
            )
            try:
                await context.bot.edit_message_text(
                    chat_id=settings.TELEGRAM_COMMUNITY_CHANNEL,
                    message_id=telegram_msg_id,
                    text=flagged_text,
                )
            except Exception as exc:
                logger.warning("Could not edit flagged channel message: %s", exc)

        # DM the admin.
        if settings.TELEGRAM_ADMIN_ID:
            admin_msg = (
                f"🚩 Community promotion #{community_id} auto-removed "
                f"after {new_flag_count} flags."
            )
            try:
                await context.bot.send_message(
                    chat_id=settings.TELEGRAM_ADMIN_ID,
                    text=admin_msg,
                )
            except Exception as exc:
                logger.warning("Could not DM admin about removed post: %s", exc)


async def _handle_lang_setting(
    query: telegram.CallbackQuery,
    telegram_id: int,
    lang: str,
    data: str,
) -> None:
    """Update language preference from the /settings inline keyboard."""
    lang_code = data.split(":", 1)[1]  # "auto", "en", or "zh"
    update_user_language(telegram_id, lang_code)

    labels = {"auto": "Auto", "en": "English", "zh": "中文"}
    label = labels.get(lang_code, lang_code)
    toast = f"Language set to {label} ✅"
    await query.answer(toast)
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass
