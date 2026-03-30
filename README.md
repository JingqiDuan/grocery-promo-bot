# Grocery Promo Bot

A bilingual Telegram bot (Chinese + English) for the Chinese-Australian community to track, share, and get reminders for supermarket promotions.

## Features

- **Deal tracking** — Add grocery deals by typing a description or uploading a flyer photo
- **AI-powered extraction** — Claude (claude-opus-4-6) extracts structured deal data (store, item, price, expiry) from natural language and images
- **Bilingual** — Automatically detects Chinese or English and responds in kind
- **Community sharing** — Share deals to a community Telegram channel with upvote/flag moderation
- **Expiry reminders** — Get a Telegram reminder 24 hours and 1 hour before a deal expires
- **Weekly scraper** — Coles weekly specials automatically scraped every Wednesday
- **Invite-only access** — New users join via invite codes or admin approval
- **Rate limiting** — 30 messages/day per user to prevent abuse
- **Moderation** — Community posts auto-removed at 3 flags; admin notified

## Prerequisites

- Python 3.11+
- An [AWS account](https://aws.amazon.com/) (for Lambda + API Gateway)
- A [Supabase account](https://supabase.com/) (for PostgreSQL)
- An [Anthropic API key](https://console.anthropic.com/) (for Claude)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- [Terraform](https://developer.hashicorp.com/terraform/install) >= 1.5 (for infrastructure)

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-org/grocery-promo-bot.git
cd grocery-promo-bot

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# 3. Install the package and dev dependencies
pip install -e ".[dev]"

# 4. Copy the example env file
cp .env.example .env
```

## Environment Variables

Edit `.env` with your real values:

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (from [console.anthropic.com](https://console.anthropic.com/)) |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather |
| `TELEGRAM_ADMIN_ID` | Your Telegram numeric user ID (admin gets special commands) |
| `TELEGRAM_COMMUNITY_CHANNEL` | Channel username or ID for shared deals (e.g. `@my_channel` or `-100123456`) |
| `SUPABASE_URL` | Your Supabase project URL |
| `SUPABASE_KEY` | Supabase `service_role` key (not the anon key) |
| `CRON_SECRET` | A secret string to authenticate cron-job.org requests |
| `DAILY_MSG_LIMIT` | Messages per user per day (default: `30`) |
| `FLAG_THRESHOLD` | Number of flags before a community post is auto-removed (default: `3`) |
| `ASIAN_GROCER_URLS` | JSON array of Asian grocery store URLs for future scrapers (default: `[]`) |

## Supabase Setup

1. Create a new project at [supabase.com](https://supabase.com/).
2. In the Supabase dashboard, open the **SQL Editor**.
3. Paste and run the contents of `schema/001_initial.sql` to create all tables and indexes.
4. Copy the **Project URL** and **service_role** key into your `.env`.

## Telegram Bot Setup

1. Open Telegram and start a chat with [@BotFather](https://t.me/BotFather).
2. Send `/newbot` and follow the prompts to create your bot.
3. Copy the bot token into `TELEGRAM_BOT_TOKEN` in your `.env`.
4. After deploying (see Terraform steps below), set the webhook:
   ```
   https://api.telegram.org/bot<TOKEN>/setWebhook?url=<WEBHOOK_URL>
   ```
   Replace `<TOKEN>` with your bot token and `<WEBHOOK_URL>` with the `webhook_url` Terraform output.
5. To create a community channel, create a Telegram channel and add the bot as an **admin** with "Post Messages" permission.

## Terraform Deploy

```bash
cd terraform

# 1. Copy the example vars file
cp terraform.tfvars.example terraform.tfvars

# 2. Edit terraform.tfvars with your real values
#    (see variables.tf for descriptions)

# 3. Initialise Terraform
terraform init

# 4. Preview the changes
terraform plan

# 5. Deploy
terraform apply

# 6. Note the outputs — you need webhook_url, remind_url, scrape_url
terraform output
```

The deployment creates:
- Three AWS Lambda functions (`bot_handler`, `reminder_handler`, `scraper_handler`)
- An HTTP API Gateway with three routes
- IAM role with `AWSLambdaBasicExecutionRole`

## cron-job.org Setup

Two cron jobs must be configured at [cron-job.org](https://cron-job.org/) (free tier is sufficient):

| Job | URL | Schedule |
|---|---|---|
| Expiry reminders | `GET <remind_url>?secret=<CRON_SECRET>` | Every hour (`0 * * * *`) |
| Coles scraper | `GET <scrape_url>?secret=<CRON_SECRET>` | Wednesday 08:00 AEST (`0 22 * * 1` in UTC, i.e., Tuesday 22:00 UTC) |

Use the `remind_url` and `scrape_url` values from `terraform output`.

## Bot Commands

| Command | Description |
|---|---|
| `/start` | Register or resume; new users prompted for an invite code |
| `/help` | Show available commands |
| `/add` | Add a new deal by typing a description in natural language |
| `/photo` | Upload a flyer/receipt photo to extract deals automatically |
| `/list` | List all your active deals |
| `/expiring` | Show deals expiring in the next 3 days |
| `/share <id>` | Share one of your deals to the community channel |
| `/community` | Browse all community-shared deals |
| `/settings` | Change your language preference or reminder timing |
| `/approve <user_id>` | (Admin) Approve a pending user |
| `/gencode [n]` | (Admin) Generate an invite code valid for `n` uses (default 1) |
| `/stats` | (Admin) Show user and promotion counts |

## Sample Conversation

### English

```
User:  Coles has chicken wings $8/kg until Tuesday
Bot:   Got it! I've saved this deal:
       🛒 Coles
       💰 Chicken Wings — $8/kg
       📅 Expires: 2026-04-01
       Would you like to share this to the community channel?

User:  /expiring
Bot:   Deals expiring soon:
       1. 🛒 Coles — Chicken Wings $8/kg (📅 2026-04-01)
```

### Chinese (中文)

```
用户:  Woolworths 牛肉卷 $12/kg，今天到期
机器人: 已保存！
        🛒 Woolworths
        💰 牛肉卷 — $12/kg
        📅 到期日：2026-03-30
        要分享到社区频道吗？

用户:  /list
机器人: 您的优惠：
        1. 🛒 Woolworths — 牛肉卷 $12/kg（📅 2026-03-30）
```

## Community Channel

The community channel aggregates deals shared by users and the weekly Coles scraper.

- Each post has an **Upvote** (👍) and **Flag** (🚩) button.
- When a post reaches `FLAG_THRESHOLD` flags (default 3) it is automatically removed and the admin is notified via DM.
- Upvote counts are stored and visible in `/community` listings.

## Moderation System

| Action | Trigger | Effect |
|---|---|---|
| Auto-remove | 3 flags on a community post | Post deleted from channel, admin DM sent |
| Ban | Admin sets user status to `banned` | User's messages silently ignored |
| Approve | `/approve <user_id>` or invite code | User status changed from `pending` to `active` |

## Architecture

```
Telegram User
     |
     | HTTPS POST (webhook)
     v
AWS API Gateway (HTTP API)
     |
     |-- POST /webhook  --> Lambda: bot_handler
     |-- GET  /remind   --> Lambda: reminder_handler
     +-- GET  /scrape   --> Lambda: scraper_handler
           |
           +-- Supabase PostgreSQL (users, promotions, community, flags)
           +-- Anthropic API (Claude claude-opus-4-6 — chat + vision)
           +-- Telegram Bot API (send messages / edit posts)

cron-job.org
     |-- hourly     --> GET /remind?secret=X   (reminder_handler)
     +-- Wednesday  --> GET /scrape?secret=X   (scraper_handler)
```

### Source Layout

```
src/grocery_bot/
  config.py              # pydantic-settings: all env vars
  handlers/
    bot_handler.py       # Lambda entrypoint for Telegram webhook
    reminder_handler.py  # Lambda entrypoint for cron reminders
    scraper_handler.py   # Lambda entrypoint for Coles scraper
  telegram/
    router.py            # Routes every incoming update
    commands.py          # /help, /list, /add, /share, etc.
    message_handler.py   # Free-text + photo handling + callbacks
    rate_limiter.py      # 30 msg/day limit
  claude/
    client.py            # GroceryBotClient — agentic tool-use loop
    tools.py             # 6 Claude tool definitions
    tool_handlers.py     # Dispatches tool calls to database
    vision.py            # Flyer photo → structured deals
  database/
    client.py            # Supabase singleton
    models.py            # Pydantic row models
    users.py             # User CRUD + invite codes
    promotions.py        # User promotion CRUD
    community.py         # Community promotions + scraper upsert
    flags.py             # Community flags
  reminders/
    checker.py           # Bitmask-based 24h/1h reminder logic
  scrapers/
    base.py              # Abstract BaseScraper
    coles.py             # Coles weekly specials scraper
  i18n/
    detector.py          # Chinese character detection
    en.py                # English string constants
    zh.py                # Simplified Chinese string constants

schema/
  001_initial.sql        # Full PostgreSQL schema

terraform/               # AWS infrastructure (Lambda + API Gateway + IAM)
tests/                   # pytest test suite
```

## Running Tests

```bash
# From the project root
pytest tests/ -q
```

## Contributing

1. Fork the repository and create a feature branch.
2. Follow the existing code style: type hints everywhere, `async`/`await` for I/O, pydantic for data validation.
3. Add or update tests in `tests/` for any new behaviour.
4. Run `pytest tests/ -q` and `mypy src/ --ignore-missing-imports` before submitting.
5. Open a pull request with a clear description of what and why.

## Licence

MIT
