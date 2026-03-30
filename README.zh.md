# 澳洲华人超市优惠机器人

面向澳洲华人社区的双语 Telegram 机器人（中文 + 英文），用于追踪、分享超市促销优惠，并在到期前发出提醒。

## 功能特色

- **优惠追踪** — 通过文字描述或上传传单照片添加优惠信息
- **AI 智能提取** — 使用 Claude（claude-opus-4-6）从自然语言和图片中提取结构化优惠数据（门店、商品、价格、到期日）
- **双语支持** — 自动识别中文或英文，并以相应语言回复
- **社区分享** — 将优惠分享至社区 Telegram 频道，支持点赞/举报管理
- **到期提醒** — 优惠到期前 24 小时和 1 小时通过 Telegram 发送提醒
- **每周自动抓取** — 每周三自动抓取 Coles 每周特价商品
- **邀请制注册** — 新用户通过邀请码或管理员审批加入
- **消息频率限制** — 每用户每天最多 30 条消息，防止滥用
- **内容管理** — 社区帖子被举报 3 次后自动删除，并通知管理员

## 前置条件

- Python 3.11 及以上版本
- [AWS 账号](https://aws.amazon.com/)（用于 Lambda + API Gateway）
- [Supabase 账号](https://supabase.com/)（用于 PostgreSQL 数据库）
- [Anthropic API 密钥](https://console.anthropic.com/)（用于 Claude）
- 从 [@BotFather](https://t.me/BotFather) 获取的 Telegram 机器人 Token
- [Terraform](https://developer.hashicorp.com/terraform/install) >= 1.5（用于基础设施部署）

## 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/your-org/grocery-promo-bot.git
cd grocery-promo-bot

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate   # Windows 系统：.venv\Scripts\activate

# 3. 安装项目及开发依赖
pip install -e ".[dev]"

# 4. 复制示例环境变量文件
cp .env.example .env
```

## 环境变量配置

编辑 `.env` 文件，填入真实值：

| 变量名 | 说明 |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API 密钥（来自 [console.anthropic.com](https://console.anthropic.com/)） |
| `TELEGRAM_BOT_TOKEN` | 从 @BotFather 获取的 Bot Token |
| `TELEGRAM_ADMIN_ID` | 管理员的 Telegram 数字用户 ID（管理员可使用特殊命令） |
| `TELEGRAM_COMMUNITY_CHANNEL` | 用于共享优惠的频道用户名或 ID（如 `@my_channel` 或 `-100123456`） |
| `SUPABASE_URL` | Supabase 项目 URL |
| `SUPABASE_KEY` | Supabase `service_role` 密钥（非匿名密钥） |
| `CRON_SECRET` | 用于验证 cron-job.org 请求的密钥字符串 |
| `DAILY_MSG_LIMIT` | 每用户每天消息上限（默认：`30`） |
| `FLAG_THRESHOLD` | 社区帖子被自动删除前的举报次数（默认：`3`） |
| `ASIAN_GROCER_URLS` | 亚洲超市 URL 的 JSON 数组，供未来抓取器使用（默认：`[]`） |

## Supabase 配置

1. 在 [supabase.com](https://supabase.com/) 创建新项目。
2. 在 Supabase 控制台打开 **SQL 编辑器**。
3. 粘贴并执行 `schema/001_initial.sql` 的内容，创建所有数据表和索引。
4. 将**项目 URL** 和 **service_role 密钥**填入 `.env`。

## Telegram 机器人配置

1. 打开 Telegram，与 [@BotFather](https://t.me/BotFather) 开始对话。
2. 发送 `/newbot`，按提示创建机器人。
3. 将 Bot Token 填入 `.env` 的 `TELEGRAM_BOT_TOKEN`。
4. 完成 Terraform 部署后，设置 Webhook：
   ```
   https://api.telegram.org/bot<TOKEN>/setWebhook?url=<WEBHOOK_URL>
   ```
   将 `<TOKEN>` 替换为你的 Bot Token，`<WEBHOOK_URL>` 替换为 Terraform 输出的 `webhook_url`。
5. 创建社区频道后，将机器人添加为**管理员**并授予"发布消息"权限。

## Terraform 部署

```bash
cd terraform

# 1. 复制示例配置文件
cp terraform.tfvars.example terraform.tfvars

# 2. 编辑 terraform.tfvars，填入真实值
#    （变量说明见 variables.tf）

# 3. 初始化 Terraform
terraform init

# 4. 预览变更
terraform plan

# 5. 部署
terraform apply

# 6. 记录输出值（需要 webhook_url、remind_url、scrape_url）
terraform output
```

部署内容包括：
- 三个 AWS Lambda 函数（`bot_handler`、`reminder_handler`、`scraper_handler`）
- 一个 HTTP API Gateway，包含三个路由
- 具有 `AWSLambdaBasicExecutionRole` 的 IAM 角色

## cron-job.org 配置

需在 [cron-job.org](https://cron-job.org/)（免费套餐即可）配置两个定时任务：

| 任务 | URL | 执行计划 |
|---|---|---|
| 到期提醒 | `GET <remind_url>?secret=<CRON_SECRET>` | 每小时（`0 * * * *`） |
| Coles 抓取 | `GET <scrape_url>?secret=<CRON_SECRET>` | 每周三 08:00 AEST（UTC 周二 22:00，即 `0 22 * * 1`） |

使用 `terraform output` 中的 `remind_url` 和 `scrape_url`。

## 机器人命令

| 命令 | 说明 |
|---|---|
| `/start` | 注册或继续使用；新用户需输入邀请码 |
| `/help` | 显示可用命令 |
| `/add` | 用自然语言输入描述，添加新优惠 |
| `/photo` | 上传传单/收据照片，自动提取优惠信息 |
| `/list` | 列出您的所有有效优惠 |
| `/expiring` | 显示未来 3 天内到期的优惠 |
| `/share <id>` | 将某条优惠分享至社区频道 |
| `/community` | 浏览所有社区共享的优惠 |
| `/settings` | 修改语言偏好或提醒时间 |
| `/approve <user_id>` | （管理员）审批待审用户 |
| `/gencode [n]` | （管理员）生成邀请码，有效次数为 `n`（默认 1 次） |
| `/stats` | （管理员）显示用户和优惠统计数据 |

## 对话示例

### 中文

```
用户:    Woolworths 牛肉卷 $12/kg，今天到期
机器人:  已保存！
         🛒 Woolworths
         💰 牛肉卷 — $12/kg
         📅 到期日：2026-03-30
         要分享到社区频道吗？

用户:    /expiring
机器人:  即将到期的优惠：
         1. 🛒 Woolworths — 牛肉卷 $12/kg（📅 2026-03-30）
```

### English

```
User:  Coles has chicken wings $8/kg until Tuesday
Bot:   Got it! I've saved this deal:
       🛒 Coles
       💰 Chicken Wings — $8/kg
       📅 Expires: 2026-04-01
       Would you like to share this to the community channel?

User:  /list
Bot:   Your deals:
       1. 🛒 Coles — Chicken Wings $8/kg (📅 2026-04-01)
```

## 社区频道

社区频道汇集了用户分享的优惠和每周 Coles 自动抓取的特价商品。

- 每条帖子都有**点赞**（👍）和**举报**（🚩）按钮。
- 当一条帖子的举报次数达到 `FLAG_THRESHOLD`（默认 3 次）时，该帖子将被自动删除，并向管理员发送私信通知。
- 点赞数保存在数据库中，可在 `/community` 列表中查看。

## 管理与审核

| 操作 | 触发条件 | 效果 |
|---|---|---|
| 自动删除 | 社区帖子被举报 3 次 | 从频道删除帖子，向管理员发送私信 |
| 封禁用户 | 管理员将用户状态设为 `banned` | 该用户的消息被静默忽略 |
| 审批用户 | `/approve <user_id>` 或邀请码 | 用户状态从 `pending` 变为 `active` |

## 系统架构

```
Telegram 用户
     |
     | HTTPS POST（Webhook）
     v
AWS API Gateway（HTTP API）
     |
     |-- POST /webhook  --> Lambda: bot_handler（处理 Telegram 消息）
     |-- GET  /remind   --> Lambda: reminder_handler（发送到期提醒）
     +-- GET  /scrape   --> Lambda: scraper_handler（抓取 Coles 特价）
           |
           +-- Supabase PostgreSQL（用户、优惠、社区、举报）
           +-- Anthropic API（Claude claude-opus-4-6 — 对话 + 图片识别）
           +-- Telegram Bot API（发送/编辑消息）

cron-job.org
     |-- 每小时    --> GET /remind?secret=X   （reminder_handler）
     +-- 每周三    --> GET /scrape?secret=X   （scraper_handler）
```

### 源码结构

```
src/grocery_bot/
  config.py              # pydantic-settings：所有环境变量
  handlers/
    bot_handler.py       # Telegram Webhook 的 Lambda 入口
    reminder_handler.py  # 定时提醒的 Lambda 入口
    scraper_handler.py   # Coles 抓取器的 Lambda 入口
  telegram/
    router.py            # 路由所有传入更新
    commands.py          # /help、/list、/add、/share 等命令
    message_handler.py   # 自由文本 + 图片处理 + 回调
    rate_limiter.py      # 每天 30 条消息限制
  claude/
    client.py            # GroceryBotClient — 工具调用循环
    tools.py             # 6 个 Claude 工具定义
    tool_handlers.py     # 将工具调用分发至数据库
    vision.py            # 传单照片 → 结构化优惠数据
  database/
    client.py            # Supabase 单例
    models.py            # Pydantic 数据模型
    users.py             # 用户 CRUD + 邀请码
    promotions.py        # 用户优惠 CRUD
    community.py         # 社区优惠 + 抓取器更新插入
    flags.py             # 社区举报
  reminders/
    checker.py           # 基于位掩码的 24h/1h 提醒逻辑
  scrapers/
    base.py              # 抽象 BaseScraper 基类
    coles.py             # Coles 每周特价抓取器
  i18n/
    detector.py          # 中文字符检测
    en.py                # 英文字符串常量
    zh.py                # 简体中文字符串常量

schema/
  001_initial.sql        # 完整的 PostgreSQL 数据库结构

terraform/               # AWS 基础设施（Lambda + API Gateway + IAM）
tests/                   # pytest 测试套件
```

## 运行测试

```bash
# 在项目根目录执行
pytest tests/ -q
```

## 贡献指南

1. Fork 仓库并创建功能分支。
2. 遵循现有代码风格：全程使用类型注解，I/O 操作使用 `async`/`await`，数据验证使用 pydantic。
3. 为任何新功能在 `tests/` 中添加或更新测试。
4. 提交前运行 `pytest tests/ -q` 和 `mypy src/ --ignore-missing-imports`。
5. 提交 Pull Request，并清晰说明改动内容和原因。

## 开源协议

MIT
