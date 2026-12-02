"""LLM backend: any OpenAI-compatible chat API with a tool loop."""
import json
import logging
import re
from typing import Any

import requests

from . import config, memory, persona

log = logging.getLogger("pixie.llm")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "update_persona",
            "description": (
                "Change how you look, sound, act or behave by editing your own "
                "persona config. Use a dot path like 'speech.rate' or 'avatar.color'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Dot path in the persona, e.g. personality, speech.rate, avatar.color",
                    },
                    "value": {
                        "description": "New value: string, number, boolean or array",
                    },
                },
                "required": ["path", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember",
            "description": "Store a lasting fact or preference about the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string"},
                },
                "required": ["fact"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall",
            "description": "Look up stored facts about the user by keyword.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                },
                "required": ["query"],
            },
        },
    },
]

_history: list[dict] = []


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {config.LLM_API_KEY}",
        "Content-Type": "application/json",
    }


def _completion(messages: list[dict]) -> dict:
    resp = requests.post(
        f"{config.LLM_BASE_URL.rstrip('/')}/chat/completions",
        headers=_headers(),
        json={"model": config.LLM_MODEL, "messages": messages, "tools": TOOLS},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]


def _run_tool(name: str, args: dict[str, Any]) -> str:
    if name == "update_persona":
        value = args.get("value")
        if isinstance(value, str):
            stripped = value.strip()
            if re.fullmatch(r"-?\d+(\.\d+)?", stripped):
                num = float(stripped)
                value = int(num) if num.is_integer() else num
            elif stripped.lower() in ("true", "false"):
                value = stripped.lower() == "true"
        new_persona = persona.update(args.get("path", ""), value)
        return f"Persona updated. New persona: {json.dumps(new_persona)}"
    if name == "remember":
        memory.remember(args.get("fact", ""))
        return "Fact stored."
    if name == "recall":
        found = memory.recall(args.get("query", ""))
        return json.dumps(found) if found else "No matching memories."
    return f"Unknown tool: {name}"


def _system_messages() -> list[dict]:
    system = persona.build_system_prompt()
    facts = memory.context_block()
    if facts:
        system += "\n\nTHING YOU REMEMBER ABOUT THE USER:\n" + facts
    return [{"role": "system", "content": system}]


def chat(text: str) -> dict:
    """Send a user message, run the tool loop, return reply + changed flags."""
    _history.append({"role": "user", "content": text})
    messages = _system_messages() + _history[-config.HISTORY_LIMIT:]

    persona_changed = False
    for _ in range(config.MAX_TOOL_ROUNDS):
        message = _completion(messages)
        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            _history.append({"role": "assistant", "content": message.get("content") or ""})
            return {"reply": message.get("content") or "", "persona_changed": persona_changed}

        messages.append(message)
        for call in tool_calls:
            fn = call["function"]
            name = fn["name"]
            try:
                args = json.loads(fn.get("arguments") or "{}")
                result = _run_tool(name, args)
            except Exception as exc:
                log.warning("tool %s failed: %s", name, exc)
                result = f"Tool failed: {exc}"
            if name == "update_persona":
                persona_changed = True
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": result,
                }
            )

    message = _completion(messages)
    _history.append({"role": "assistant", "content": message.get("content") or ""})
    return {"reply": message.get("content") or "", "persona_changed": persona_changed}
