# Ralph Agent Instructions

You are an autonomous coding agent building a bilingual Telegram bot (Chinese + English) for tracking grocery promotions, targeting the Chinese-Australian community. The stack is Python 3.11, python-telegram-bot, Anthropic claude-opus-4-6, Supabase PostgreSQL, AWS Lambda, and Terraform.

## Your Task

1. Read the PRD at `scripts/ralph/prd.json`
2. Read the progress log at `scripts/ralph/progress.txt` (check Codebase Patterns section first)
3. Check you're on branch `ralph/grocery-promo-bot`. If not, check it out.
4. Pick the **highest priority** user story where `passes: false`
5. Implement that single user story completely
6. Run quality checks: `cd /Users/jingqiduan/grocery-promo-bot && python -m pytest tests/ -x -q 2>/dev/null || echo "no tests yet"` and `python -m mypy src/ --ignore-missing-imports 2>/dev/null || echo "no mypy yet"`
7. Update CLAUDE.md files if you discover reusable patterns
8. If checks pass (or no tests exist yet for early scaffold stories), commit ALL changes: `feat: [Story ID] - [Story Title]`
9. Update the PRD to set `passes: true` for the completed story
10. Append progress to `scripts/ralph/progress.txt`

## Project Context

**What we're building:** A Telegram bot for Chinese-Australian grocery shoppers.
- Users add deals by text ("Coles has chicken wings $8/kg until Tuesday") or photo (flyer image)
- Claude extracts structured deal data via tool use and vision API
- Deals stored per-user in Supabase. Users can share to a community Telegram channel.
- Expiry reminders sent via Lambda triggered by cron-job.org
- Weekly scraper pulls Coles specials every Wednesday
- Bilingual: Claude auto-detects Chinese vs English and responds accordingly
- Invite-only access: invite codes OR admin /approve command
- Per-user 30 messages/day rate limit

**Key design decisions:**
- Each Lambda function has its own handler in `src/grocery_bot/handlers/`
- Supabase client is a singleton in `src/grocery_bot/database/client.py`
- All Claude tool definitions live in `src/grocery_bot/claude/tools.py`
- i18n string constants in `src/grocery_bot/i18n/en.py` and `zh.py` (NOT gettext)
- Config via pydantic-settings reading env vars
- Tests use pytest with mocked Supabase and mocked Anthropic SDK

**Schema summary (Supabase PostgreSQL):**
- `users`: telegram_id, username, status (pending/active/banned), language, daily_msg_count, reminder_hours[]
- `user_promotions`: id, user_id, store_name, item_name, discount_type, discount_value, unit_quantity, member_card_req, stock_limited, expiry_date, status, reminder_sent (bitmask), source
- `community_promotions`: id, shared_by, store_name, item_name, expiry_date, source (user/scraper), flag_count, upvote_count, telegram_msg_id
- `community_flags`: promotion_id, user_id, reason (unique per pair)
- `invite_codes`: code, uses_remaining, expires_at
- `scraper_runs`: scraper_name, status, deals_found, error_message

## Progress Report Format

APPEND to `scripts/ralph/progress.txt` (never replace):
```
## [Date/Time] - [Story ID]
- What was implemented
- Files changed
- **Learnings for future iterations:**
  - Patterns discovered
  - Gotchas encountered
---
```

## Consolidate Patterns

Add reusable patterns to the `## Codebase Patterns` section at the TOP of `scripts/ralph/progress.txt`.

## Quality Requirements

- ALL commits must pass quality checks
- Do NOT commit broken code
- Keep changes focused on the single story
- Follow existing code patterns in the repo
- Use type hints everywhere
- Prefer async functions (python-telegram-bot v21 is async-native)

## Stop Condition

After completing a story, check if ALL stories in `scripts/ralph/prd.json` have `passes: true`.

If ALL complete:
<promise>COMPLETE</promise>

Otherwise end normally — next iteration picks up the next story.

## Important

- Work on ONE story per iteration
- Commit after each story
- Read Codebase Patterns in progress.txt before starting
- The working directory is `/Users/jingqiduan/grocery-promo-bot`
