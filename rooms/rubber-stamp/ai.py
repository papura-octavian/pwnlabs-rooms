"""A tiny client for the language model of the platform (Ollama's /api/chat)."""
import json
import os
import urllib.request

# Both are set by the platform for rooms with "usesAi" in room.json.
AI_URL = os.environ.get("PWNLABS_AI_URL", "http://127.0.0.1:11434").rstrip("/")
AI_MODEL = os.environ.get("PWNLABS_AI_MODEL", "qwen3.5:9b")


def chat(messages: list[dict], tools: list[dict]) -> dict:
    """One turn of the conversation. Returns the model's message, maybe with tool_calls."""
    body = {
        "model": AI_MODEL,
        "messages": messages,
        "tools": tools,
        "stream": False,
        "think": False,  # answers in a second or two instead of half a minute
        "keep_alive": "15m",
        # Temperature 0: the same input gives (almost always) the same behaviour.
        "options": {"temperature": 0, "num_ctx": 6144, "num_predict": 300},
    }
    request = urllib.request.Request(
        AI_URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    # The first call may have to load the model into memory.
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)["message"]


def why_not(error: Exception) -> str:
    """Why the model did not answer, for the player."""
    if getattr(error, "code", 0) == 429:
        return "you have no AI answers left in this session. Ask your teacher for more."
    return "the AI model does not answer. Tell your teacher."


def tool(name: str, description: str, **parameters: str) -> dict:
    """Describes a tool to the model; every parameter is a required string."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {key: {"type": "string", "description": text} for key, text in parameters.items()},
                "required": list(parameters),
            },
        },
    }
