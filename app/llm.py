"""Thin OpenAI API wrapper using httpx (avoids jiter DLL dependency)."""

from __future__ import annotations

import httpx

from app.config import settings

_API_URL = "https://api.openai.com/v1/chat/completions"


def chat_completion(
    messages: list[dict],
    *,
    model: str | None = None,
    temperature: float = 0,
    max_tokens: int = 512,
) -> str:
    resp = httpx.post(
        _API_URL,
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model or settings.openai_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()
