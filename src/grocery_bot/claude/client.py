"""Claude chat client with agentic tool-use loop."""

from __future__ import annotations

import datetime
import json
import logging
from typing import Any

import anthropic

from grocery_bot.claude.tool_handlers import handle_tool_call
from grocery_bot.claude.tools import TOOLS
from grocery_bot.config import settings

logger = logging.getLogger(__name__)

# Per-user rolling message history (last 20 turns) keyed by telegram user_id.
_history: dict[int, list[dict[str, Any]]] = {}

_MAX_HISTORY_TURNS = 20
_MODEL = "claude-opus-4-6"

_SYSTEM_PROMPT_TEMPLATE = """\
You are a helpful bilingual grocery deal assistant for the Chinese-Australian community.
Today's date is {today}.

You help users track supermarket promotions and deals at stores like Coles, Woolworths, ALDI, IGA, and Asian grocery stores.
Users can:
- Add deals by describing them in natural language or uploading a flyer photo.
- Search, update, or review their saved deals.
- Browse community-shared deals from other users and scrapers.
- Get reminders before deals expire.

Language setting: {language_instruction}

Always respond in the user's preferred language. If language is "auto", detect from the user's message:
- If the message contains Chinese characters, reply in Simplified Chinese.
- Otherwise reply in English.

Be concise, friendly, and practical. Use emoji sparingly to make deal summaries scannable.
When saving or retrieving deals, always use the provided tools rather than making up data.
"""


def _build_system_prompt(language: str) -> str:
    today = datetime.date.today().isoformat()
    if language == "zh":
        language_instruction = "Reply in Simplified Chinese (简体中文)."
    elif language == "en":
        language_instruction = "Reply in English."
    else:
        language_instruction = (
            "Auto-detect: reply in the same language as the user's message. "
            "Use Simplified Chinese if Chinese characters are present, otherwise English."
        )
    return _SYSTEM_PROMPT_TEMPLATE.format(
        today=today, language_instruction=language_instruction
    )


class GroceryBotClient:
    """Anthropic-powered chat client with agentic tool loop."""

    def __init__(self) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def chat(
        self, user_id: int, message: str, language: str = "auto"
    ) -> str:
        """Send a message and run the tool loop until a final text response is produced."""
        history = _history.setdefault(user_id, [])

        # Append the new user message.
        history.append({"role": "user", "content": message})

        system_prompt = _build_system_prompt(language)

        try:
            response_text = await self._run_tool_loop(user_id, history, system_prompt)
        except anthropic.APIError as exc:
            logger.error("Anthropic API error for user %d: %s", user_id, exc)
            if language == "zh":
                return "抱歉，AI助手暂时无法响应，请稍后再试。"
            return "Sorry, the assistant is temporarily unavailable. Please try again later."

        # Trim history to last _MAX_HISTORY_TURNS turns (each turn = 1 user + 1 assistant msg).
        max_messages = _MAX_HISTORY_TURNS * 2
        if len(history) > max_messages:
            _history[user_id] = history[-max_messages:]

        return response_text

    async def _run_tool_loop(
        self,
        user_id: int,
        history: list[dict[str, Any]],
        system_prompt: str,
    ) -> str:
        """Call the API, handle tool use blocks, and return the final text response."""
        while True:
            response = await self._client.messages.create(
                model=_MODEL,
                max_tokens=4096,
                system=system_prompt,
                tools=TOOLS,  # type: ignore[arg-type]
                messages=history,
                thinking={"type": "adaptive"},  # type: ignore[arg-type]
            )

            if response.stop_reason == "tool_use":
                # Extract all tool_use content blocks.
                tool_use_blocks = [
                    block for block in response.content if block.type == "tool_use"
                ]

                # Append the full assistant message (may include thinking + text + tool_use).
                history.append({"role": "assistant", "content": response.content})

                # Build tool results for all tool calls.
                tool_results: list[dict[str, Any]] = []
                for block in tool_use_blocks:
                    try:
                        result = await handle_tool_call(
                            block.name, block.input, user_id  # type: ignore[arg-type]
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.error(
                            "Tool %s failed for user %d: %s", block.name, user_id, exc
                        )
                        result = {"error": str(exc)}

                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result),
                        }
                    )

                # Append tool results as a user message.
                history.append({"role": "user", "content": tool_results})

                # Loop back to call the API again.
                continue

            # stop_reason is "end_turn" (or other): extract text response.
            text_blocks = [
                block for block in response.content if block.type == "text"
            ]
            response_text = "\n".join(block.text for block in text_blocks).strip()

            # Append assistant response to history.
            history.append({"role": "assistant", "content": response_text})

            return response_text or "(no response)"
