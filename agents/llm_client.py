"""
Thin wrapper around the Groq API used by PALL-Text / PALL-VLM.

Design goal: the rest of the app never has to know whether a real
model is behind an agent call. If `groq` is installed and
GROQ_API_KEY is configured, we call Groq for real (text + vision).
Otherwise `available()` returns False and the calling agent falls
back to its own deterministic rule-based logic, so the whole system
still runs end-to-end with zero external dependencies / API keys.

This module intentionally keeps the exact same public interface as
before (`available()`, `ask_text(...)`, `ask_vision(...)`) so that
agents/pall_text.py and agents/pall_vlm.py -- and everything upstream
of them -- did not need to change at all when swapping providers.
"""
import base64
from flask import current_app

try:
    from groq import Groq  # type: ignore
    _GROQ_IMPORT_OK = True
except ImportError:
    _GROQ_IMPORT_OK = False

_client = None


def available() -> bool:
    return _GROQ_IMPORT_OK and bool(current_app.config.get("GROQ_API_KEY"))


def _get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=current_app.config["GROQ_API_KEY"])
    return _client


def ask_text(system_prompt: str, user_message: str, max_tokens: int = 500) -> str:
    """Plain text completion. Raises if the model isn't available --
    callers should check `available()` first."""
    client = _get_client()
    resp = client.chat.completions.create(
        model=current_app.config["GROQ_TEXT_MODEL"],
        max_tokens=max_tokens,
        temperature=0.3,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )
    return resp.choices[0].message.content or ""


def ask_vision(system_prompt: str, user_message: str, image_path: str, media_type: str,
               max_tokens: int = 600) -> str:
    """Vision completion for X-ray analysis."""
    client = _get_client()
    with open(image_path, "rb") as f:
        image_b64 = base64.standard_b64encode(f.read()).decode("utf-8")

    resp = client.chat.completions.create(
        model=current_app.config["GROQ_VISION_MODEL"],
        max_tokens=max_tokens,
        temperature=0.2,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_message},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{media_type};base64,{image_b64}"},
                    },
                ],
            },
        ],
    )
    return resp.choices[0].message.content or ""
