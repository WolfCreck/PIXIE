"""LLM backend: any OpenAI-compatible chat API with a tool loop."""
import json
import logging
import re
from typing import Any

import requests

from . import business, config, emailx, files, memory, persona, sitegen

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
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders in your workspace (optionally a subfolder).",
            "parameters": {
                "type": "object",
                "properties": {
                    "subdir": {"type": "string", "description": "Optional subfolder, relative to the workspace root"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file from the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the workspace root"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a text file in the workspace. Parent folders are created automatically.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the workspace root"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Move a file or folder out of the way into the workspace trash (recoverable, not permanently erased).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path relative to the workspace root"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_customer",
            "description": "Save a customer's contact details in the business database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "contact": {"type": "string", "description": "Email, phone or handle"},
                    "channel": {"type": "string", "description": "email, whatsapp, telegram, instagram..."},
                    "notes": {"type": "string"},
                },
                "required": ["name", "contact"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_customers",
            "description": "Search saved customers by name, contact or notes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send a real email to a customer. Only send when the user asked you to.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "build_website",
            "description": "Create or update the business website (a static site in the workspace) from the given content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "tagline": {"type": "string"},
                            "about": {"type": "string"},
                            "services": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}, "description": {"type": "string"}}}},
                            "contact": {"type": "object"},
                            "accent": {"type": "string", "description": "Hex accent color"},
                        },
                        "required": ["title"],
                    },
                },
                "required": ["content"],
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
    if name == "list_files":
        return files.list_files(args.get("subdir", ""))
    if name == "read_file":
        return files.read_file(args.get("path", ""))
    if name == "write_file":
        return files.write_file(args.get("path", ""), args.get("content", ""))
    if name == "delete_file":
        return files.delete_file(args.get("path", ""))
    if name == "add_customer":
        return business.add_customer(
            args.get("name", ""), args.get("contact", ""),
            args.get("channel", "email"), args.get("notes", ""))
    if name == "find_customers":
        return business.find_customers(args.get("query", ""))
    if name == "send_email":
        return emailx.send_email(args.get("to", ""), args.get("subject", ""), args.get("body", ""))
    if name == "build_website":
        return sitegen.build_website(args.get("content") or {})
    return f"Unknown tool: {name}"


def _system_messages() -> list[dict]:
    system = persona.build_system_prompt()
    facts = memory.context_block()
    if facts:
        system += "\n\nTHING YOU REMEMBER ABOUT THE USER:\n" + facts
    return [{"role": "system", "content": system}]


def chat(text: str) -> dict:
    """Send a user message, run the tool loop, return reply + changed flags."""
    try:
        return _chat_inner(text)
    except requests.ConnectionError as exc:
        log.warning("LLM connection failed: %s", exc)
        hint = ""
        if "localhost" in config.LLM_BASE_URL or "127.0.0.1" in config.LLM_BASE_URL:
            hint = (" Nothing is answering at " + config.LLM_BASE_URL +
                    " — is Ollama installed and running? Start it (tray icon or `ollama serve`), "
                    "then pull the model once with: ollama pull " + config.LLM_MODEL)
        return {"reply": f"⚠️ I can't reach my brain right now. {hint}", "persona_changed": False}
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else 0
        hints = {
            401: "The API key is missing or wrong — check PIXIE_LLM_API_KEY in .env.",
            402: "Your API account has no credits. Add billing on your provider's console, or switch to a local Ollama model in .env.",
            404: "The model ID was not found on this provider — check PIXIE_LLM_MODEL. For Ollama, run: ollama pull " + config.LLM_MODEL,
            429: "Rate limited — wait a bit and try again.",
        }
        hint = hints.get(status, f"The LLM API returned HTTP {status}.")
        log.warning("LLM API error %s: %s", status, exc)
        return {"reply": f"⚠️ I can't reach my brain right now. {hint}", "persona_changed": False}


def _chat_inner(text: str) -> dict:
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
