"""Telegram command handlers for the Grocery Promo Bot."""

from __future__ import annotations

import random
import string
from typing import Optional

import telegram
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from grocery_bot.config import settings
from grocery_bot.database import community as community_db
from grocery_bot.database import promotions as promotions_db
from grocery_bot.database.client import get_supabase
from grocery_bot.database.models import CommunityPromotion, UserPromotion
from grocery_bot.database.users import (
    create_invite_code,
    get_user,
    update_user_status,
)
from grocery_bot.i18n import get_string
from grocery_bot.telegram.router import get_user_language


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_promotion(promo: UserPromotion, lang: str) -> str:
    """Format a UserPromotion as a Telegram-ready string."""
    lines = [f"🛒 *{promo.store_name}* — {promo.item_name}"]
    if promo.sale_price is not None:
        lines.append(f"💰 ${promo.sale_price:.2f}")
    elif promo.discount_value is not None:
        if promo.discount_type == "percentage":
            lines.append(f"💰 {promo.discount_value:.0f}% off")
        else:
            lines.append(f"💰 ${promo.discount_value:.2f} off")
    if promo.unit_quantity:
        lines.append(f"📦 {promo.unit_quantity}")
    if promo.expiry_date:
        lines.append(f"📅 {promo.expiry_date}")
    if promo.member_card_req:
        lines.append("🏷 Member card required")
    if promo.stock_limited:
        lines.append("⚡ While stocks last")
    if promo.id is not None:
        lines.append(f"🔢 ID: `{promo.id}`")
    return "\n".join(lines)


def _format_community_promotion(promo: CommunityPromotion, lang: str) -> str:
    """Format a CommunityPromotion as a Telegram-ready string."""
    lines = [f"🛒 *{promo.store_name}* — {promo.item_name}"]
    if promo.sale_price is not None:
        lines.append(f"💰 ${promo.sale_price:.2f}")
    elif promo.discount_value is not None:
        if promo.discount_type == "percentage":
            lines.append(f"💰 {promo.discount_value:.0f}% off")
        else:
            lines.append(f"💰 ${promo.discount_value:.2f} off")
    if promo.unit_quantity:
        lines.append(f"📦 {promo.unit_quantity}")
    if promo.expiry_date:
        lines.append(f"📅 {promo.expiry_date}")
    if promo.member_card_req:
        lines.append("🏷 Member card required")
    if promo.stock_limited:
        lines.append("⚡ While stocks last")
    lines.append(f"👍 {promo.upvote_count}  🚩 {promo.flag_count}")
    if promo.id is not None:
        lines.append(f"🔢 ID: `{promo.id}`")
    return "\n".join(lines)


def _is_admin(telegram_id: int) -> bool:
    return telegram_id == settings.TELEGRAM_ADMIN_ID


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

async def handle_command(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Dispatch Telegram commands to the appropriate handler."""
    if not update.message or not update.effective_user:
        return

    text = update.message.text or ""
    parts = text.strip().split()
    command = parts[0].lower().lstrip("/")
    # Strip @BotName suffix if present
    if "@" in command:
        command = command.split("@")[0]

    telegram_id = update.effective_user.id
    lang = get_user_language(telegram_id)

    handlers = {
        "help": _cmd_help,
        "list": _cmd_list,
        "expiring": _cmd_expiring,
        "add": _cmd_add,
        "photo": _cmd_photo,
        "share": _cmd_share,
        "community": _cmd_community,
        "settings": _cmd_settings,
        "approve": _cmd_approve,
        "gencode": _cmd_gencode,
        "stats": _cmd_stats,
    }

    handler = handlers.get(command)
    if handler:
        await handler(update, context, lang, parts[1:])
    # Unknown commands are silently ignored


# ---------------------------------------------------------------------------
# Individual command handlers
# ---------------------------------------------------------------------------

async def _cmd_help(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    await update.message.reply_text(  # type: ignore[union-attr]
        get_string("HELP_TEXT", lang),
        parse_mode=ParseMode.MARKDOWN,
    )


async def _cmd_list(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    promos = promotions_db.get_user_promotions(telegram_id, {"status": "active"})

    if not promos:
        no_deals = "No active deals." if lang != "zh" else "没有有效特价。"
        await update.message.reply_text(no_deals)  # type: ignore[union-attr]
        return

    chunks = [_format_promotion(p, lang) for p in promos]
    reply = "\n\n".join(chunks)
    # Telegram message limit is 4096 chars; split if needed
    if len(reply) > 4000:
        reply = reply[:4000] + "…"
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _cmd_expiring(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    promos = promotions_db.get_expiring_promotions(hours=72)
    user_promos = [p for p in promos if p.user_id == telegram_id]

    if not user_promos:
        no_exp = "No deals expiring in the next 3 days." if lang != "zh" else "未来3天内没有到期特价。"
        await update.message.reply_text(no_exp)  # type: ignore[union-attr]
        return

    chunks = [_format_promotion(p, lang) for p in user_promos]
    reply = "\n\n".join(chunks)
    if len(reply) > 4000:
        reply = reply[:4000] + "…"
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _cmd_add(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    context.user_data["awaiting_deal"] = True  # type: ignore[index]
    prompt = (
        "Please describe the deal (e.g. 'Coles chicken wings $8/kg until Sunday')."
        if lang != "zh"
        else "请描述特价（例如：'Coles 鸡翅 $8/kg 本周日截止'）。"
    )
    await update.message.reply_text(prompt)  # type: ignore[union-attr]


async def _cmd_photo(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    context.user_data["awaiting_photo"] = True  # type: ignore[index]
    await update.message.reply_text(get_string("PHOTO_PROMPT", lang))  # type: ignore[union-attr]


async def _cmd_share(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    if not args:
        usage = "Usage: /share <deal_id>" if lang != "zh" else "用法：/share <特价编号>"
        await update.message.reply_text(usage)  # type: ignore[union-attr]
        return

    try:
        promo_id = int(args[0])
    except ValueError:
        err = "Invalid deal ID." if lang != "zh" else "无效的特价编号。"
        await update.message.reply_text(err)  # type: ignore[union-attr]
        return

    telegram_id = update.effective_user.id  # type: ignore[union-attr]

    try:
        community_id = community_db.share_promotion(promo_id, telegram_id)
    except Exception:
        await update.message.reply_text(get_string("ERROR_GENERIC", lang))  # type: ignore[union-attr]
        return

    # Fetch the community promotion to build the channel message
    client = get_supabase()
    result = (
        client.table("community_promotions")
        .select("*")
        .eq("id", community_id)
        .single()
        .execute()
    )
    cp = CommunityPromotion(**result.data)

    channel_text = _format_community_promotion(cp, lang)
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("👍 Upvote", callback_data=f"upvote:{community_id}"),
            InlineKeyboardButton("🚩 Flag", callback_data=f"flag:{community_id}"),
        ]
    ])

    try:
        channel_msg = await context.bot.send_message(
            chat_id=settings.TELEGRAM_COMMUNITY_CHANNEL,
            text=channel_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=keyboard,
        )
        community_db.update_telegram_msg_id(community_id, channel_msg.message_id)
    except Exception:
        # Channel post failed but local share succeeded; notify user
        pass

    await update.message.reply_text(  # type: ignore[union-attr]
        get_string("SHARE_POSTED", lang).format(community_id=community_id)
    )


async def _cmd_community(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    promos = community_db.get_community_promotions({})

    if not promos:
        no_comm = "No community deals yet." if lang != "zh" else "暂无社区特价。"
        await update.message.reply_text(no_comm)  # type: ignore[union-attr]
        return

    chunks = [_format_community_promotion(p, lang) for p in promos[:20]]  # cap at 20
    reply = "\n\n".join(chunks)
    if len(reply) > 4000:
        reply = reply[:4000] + "…"
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _cmd_settings(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    user = get_user(telegram_id)
    current_lang = (user.language if user else "auto") or "auto"
    reminder_hours = (user.reminder_hours if user else [24]) or [24]

    lang_label = {"auto": "Auto", "en": "English", "zh": "中文"}.get(current_lang, current_lang)
    if lang == "zh":
        text = (
            f"⚙️ *设置*\n\n"
            f"语言：{lang_label}\n"
            f"提醒时间：{', '.join(str(h) + '小时前' for h in reminder_hours)}\n\n"
            "选择您的首选语言："
        )
    else:
        text = (
            f"⚙️ *Settings*\n\n"
            f"Language: {lang_label}\n"
            f"Reminder: {', '.join(str(h) + 'h before expiry' for h in reminder_hours)}\n\n"
            "Select your preferred language:"
        )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Auto", callback_data="lang:auto"),
            InlineKeyboardButton("English", callback_data="lang:en"),
            InlineKeyboardButton("中文", callback_data="lang:zh"),
        ]
    ])
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)  # type: ignore[union-attr]


async def _cmd_approve(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    if not _is_admin(telegram_id):
        return

    if not args:
        await update.message.reply_text("Usage: /approve <user_id>")  # type: ignore[union-attr]
        return

    try:
        target_id = int(args[0])
    except ValueError:
        await update.message.reply_text("Invalid user ID.")  # type: ignore[union-attr]
        return

    update_user_status(target_id, "active")

    # Notify the approved user
    target_user = get_user(target_id)
    target_lang = (target_user.language if target_user else "en") or "en"
    try:
        await context.bot.send_message(
            chat_id=target_id,
            text=get_string("ACCESS_APPROVED", target_lang),
        )
    except Exception:
        pass

    await update.message.reply_text(f"User {target_id} approved. ✅")  # type: ignore[union-attr]


async def _cmd_gencode(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    if not _is_admin(telegram_id):
        return

    uses = 1
    if args:
        try:
            uses = int(args[0])
        except ValueError:
            pass

    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    create_invite_code(code, telegram_id, uses_remaining=uses)
    await update.message.reply_text(f"Invite code: `{code}` (uses: {uses})", parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]


async def _cmd_stats(
    update: telegram.Update,
    context: ContextTypes.DEFAULT_TYPE,
    lang: str,
    args: list[str],
) -> None:
    telegram_id = update.effective_user.id  # type: ignore[union-attr]
    if not _is_admin(telegram_id):
        return

    client = get_supabase()

    # User counts by status
    users_result = client.table("users").select("status").execute()
    user_counts: dict[str, int] = {}
    for row in users_result.data:
        s = row["status"]
        user_counts[s] = user_counts.get(s, 0) + 1

    # Total user promotions
    promos_result = client.table("user_promotions").select("id", count="exact").execute()
    total_promos = promos_result.count or len(promos_result.data)

    # Total community promotions
    comm_result = client.table("community_promotions").select("id", count="exact").execute()
    total_comm = comm_result.count or len(comm_result.data)

    lines = [
        "📊 *Bot Statistics*\n",
        "*Users:*",
    ]
    for status, count in sorted(user_counts.items()):
        lines.append(f"  • {status}: {count}")
    lines.append(f"\n*Total user deals:* {total_promos}")
    lines.append(f"*Community deals:* {total_comm}")

    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)  # type: ignore[union-attr]
