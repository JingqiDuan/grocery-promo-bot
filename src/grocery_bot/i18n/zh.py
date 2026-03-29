WELCOME_NEW = (
    "欢迎使用超市特价机器人！🛒\n\n"
    "这个机器人帮助您跟踪超市优惠和促销活动。\n\n"
    "本服务仅限受邀用户使用。请输入您的邀请码以开始使用。"
)

WELCOME_BACK = "欢迎回来！今天有什么超市特价需要我帮您处理吗？🛒"

PENDING_ACCESS = (
    "您的账户正在等待审核。⏳\n\n"
    "请等待管理员批准您的访问权限，"
    "或输入有效的邀请码。"
)

BANNED = ""  # 静默忽略

INVALID_CODE = "邀请码无效或已过期。请重试或联系管理员。"

CODE_ACCEPTED = (
    "邀请码已接受！✅ 您的账户现已激活。\n\n"
    "输入 /help 查看我能为您做什么。"
)

REQUEST_SENT = (
    "访问申请已发送。✉️ 管理员将很快审核您的申请。\n\n"
    "批准后您将收到通知。"
)

HELP_TEXT = (
    "🛒 *超市特价机器人指令*\n\n"
    "/add — 添加新特价（文字描述）\n"
    "/photo — 从传单照片中添加特价\n"
    "/list — 查看您的有效特价\n"
    "/expiring — 查看3天内到期的特价\n"
    "/share <id> — 将特价分享到社区频道\n"
    "/community — 浏览社区特价\n"
    "/settings — 更改语言和提醒设置\n"
    "/stats — 查看您的特价统计数据\n"
    "/help — 显示此帮助信息\n\n"
    "您也可以直接用文字描述一个特价，我会为您保存！"
)

RATE_LIMITED = (
    "您已达到今日消息上限（30条）。⚠️\n\n"
    "请明天再试。"
)

PHOTO_PROMPT = (
    "请发送超市传单或收据的照片。📸\n\n"
    "我会为您提取其中的所有特价信息。"
)

PHOTO_SELECT_PROMPT = (
    "我在您的照片中找到了以下特价。"
    "请回复您想保存的特价编号（例如 *1 3 5*），"
    "或输入 *全部* 保存所有特价。\n\n"
    "输入 *取消* 放弃。"
)

NO_DEALS_FOUND = (
    "我在那张照片中找不到任何特价信息。😕\n\n"
    "请尝试发送更清晰的照片，或用文字描述特价。"
)

DEAL_ADDED = "特价已保存！✅ {store_name} — {item_name}"

DEAL_MARKED_USED = "特价已标记为已使用。✓"

REMINDER_24H = (
    "⏰ *特价到期提醒*\n\n"
    "您的特价将在约24小时后到期：\n"
    "🏪 {store_name}\n"
    "🛍 {item_name}\n"
    "📅 到期日：{expiry_date}"
)

REMINDER_1H = (
    "⚠️ *特价即将到期！*\n\n"
    "您的特价将在约1小时后到期：\n"
    "🏪 {store_name}\n"
    "🛍 {item_name}\n"
    "📅 到期日：{expiry_date}"
)

SHARE_POSTED = "特价已分享到社区频道！🎉 编号：{community_id}"

FLAG_RECORDED = "已举报该特价。感谢您帮助维护社区环境。🚩"

FLAG_REMOVED = (
    "⚠️ 该社区特价因收到多次举报已被删除。"
)

SCRAPER_UNAVAILABLE = (
    "每周特价抓取器目前不可用。"
    "请稍后再查看，或手动添加特价。"
)

SETTINGS_UPDATED = "设置已更新！✅"

ACCESS_APPROVED = (
    "您的访问已获批准！✅\n\n"
    "欢迎使用超市特价机器人。输入 /help 开始使用。"
)

ERROR_GENERIC = (
    "抱歉，出现了一些问题。😕 请稍后再试。\n\n"
    "如果问题持续存在，请联系管理员。"
)
