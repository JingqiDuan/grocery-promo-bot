WELCOME_NEW = (
    "Welcome to Grocery Promo Bot! 🛒\n\n"
    "This bot helps you track grocery deals and promotions.\n\n"
    "Access is invite-only. Please enter your invite code to get started."
)

WELCOME_BACK = "Welcome back! How can I help you with grocery deals today? 🛒"

PENDING_ACCESS = (
    "Your account is pending approval. ⏳\n\n"
    "Please wait for an admin to approve your access, "
    "or enter a valid invite code."
)

BANNED = ""  # silently ignored

INVALID_CODE = "Invalid or expired invite code. Please try again or contact an admin."

CODE_ACCEPTED = (
    "Invite code accepted! ✅ Your account is now active.\n\n"
    "Type /help to see what I can do for you."
)

REQUEST_SENT = (
    "Access request sent. ✉️ An admin will review your request shortly.\n\n"
    "You'll be notified when approved."
)

HELP_TEXT = (
    "🛒 *Grocery Promo Bot Commands*\n\n"
    "/add — Add a new deal (text description)\n"
    "/photo — Add deals from a flyer photo\n"
    "/list — View your active deals\n"
    "/expiring — View deals expiring in 3 days\n"
    "/share <id> — Share a deal to the community channel\n"
    "/community — Browse community deals\n"
    "/settings — Change language and reminder settings\n"
    "/stats — View your deal statistics\n"
    "/help — Show this help message\n\n"
    "You can also just describe a deal in plain text and I'll save it for you!"
)

RATE_LIMITED = (
    "You've reached your daily message limit (30 messages). ⚠️\n\n"
    "Please try again tomorrow."
)

PHOTO_PROMPT = (
    "Please send me a photo of the grocery flyer or receipt. 📸\n\n"
    "I'll extract all the deals from it for you."
)

PHOTO_SELECT_PROMPT = (
    "I found the following deals in your photo. "
    "Reply with the numbers of the deals you want to save (e.g. *1 3 5*), "
    "or type *all* to save everything.\n\n"
    "Type *cancel* to discard."
)

NO_DEALS_FOUND = (
    "I couldn't find any deals in that photo. 😕\n\n"
    "Please try a clearer photo or describe the deal in text."
)

DEAL_ADDED = "Deal saved! ✅ {store_name} — {item_name}"

DEAL_MARKED_USED = "Deal marked as used. ✓"

REMINDER_24H = (
    "⏰ *Deal Expiry Reminder*\n\n"
    "Your deal expires in about 24 hours:\n"
    "🏪 {store_name}\n"
    "🛍 {item_name}\n"
    "📅 Expires: {expiry_date}"
)

REMINDER_1H = (
    "⚠️ *Deal Expiring Soon!*\n\n"
    "Your deal expires in about 1 hour:\n"
    "🏪 {store_name}\n"
    "🛍 {item_name}\n"
    "📅 Expires: {expiry_date}"
)

SHARE_POSTED = "Deal shared to the community channel! 🎉 ID: {community_id}"

FLAG_RECORDED = "Deal flagged. Thank you for helping keep the community clean. 🚩"

FLAG_REMOVED = (
    "⚠️ This community deal has been removed after receiving multiple flags."
)

SCRAPER_UNAVAILABLE = (
    "The weekly specials scraper is currently unavailable. "
    "Please check back later or add deals manually."
)

SETTINGS_UPDATED = "Settings updated! ✅"

ACCESS_APPROVED = (
    "Your access has been approved! ✅\n\n"
    "Welcome to Grocery Promo Bot. Type /help to get started."
)

ERROR_GENERIC = (
    "Sorry, something went wrong. 😕 Please try again later.\n\n"
    "If the problem persists, contact an admin."
)
