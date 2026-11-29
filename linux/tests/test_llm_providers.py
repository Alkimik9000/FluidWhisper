"""Tests for AI text cleanup LLM providers and fallback behavior."""

from __future__ import annotations

from pathlib import Path

import httpx
import respx

from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.llm.base import strip_thinking_tags
from fluidvoice_linux.llm.providers import (
    AnthropicLLMProvider,
    GeminiLLMProvider,
    OpenAICompatibleLLMProvider,
    cleanup_with_fallback,
)
from fluidvoice_linux.secrets import SecretStore


def test_strip_thinking_tags() -> None:
    raw = "<think>internal reasoning\nstep 2</think>\n\nHello, world!"
    assert strip_thinking_tags(raw) == "Hello, world!"


@respx.mock
def test_openai_compatible_llm_cleanup() -> None:
    respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={"choices": [{"message": {"content": "<think>clean</think>Let's meet tomorrow at 3 PM."}}]},
        )
    )
    provider = OpenAICompatibleLLMProvider("openai", "https://api.openai.com/v1", "gpt-4o-mini", "sk-test")
    res = provider.cleanup("um let's meet like tomorrow at 3 pm", "Clean up")
    assert res.text == "Let's meet tomorrow at 3 PM."
    assert res.fell_back is False


@respx.mock
def test_anthropic_llm_cleanup() -> None:
    route = respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"type": "text", "text": "Polished by Claude."}]},
        )
    )
    provider = AnthropicLLMProvider("https://api.anthropic.com/v1", "claude-3-5-haiku-latest", "sk-ant-test")
    res = provider.cleanup("polished by claude", "Clean up")
    assert res.text == "Polished by Claude."
    assert route.calls.last.request.headers["x-api-key"] == "sk-ant-test"


@respx.mock
def test_gemini_llm_cleanup() -> None:
    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent").mock(
        return_value=httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Polished by Gemini."}]}}]},
        )
    )
    provider = GeminiLLMProvider("https://generativelanguage.googleapis.com/v1beta", "gemini-2.5-flash", "AIzaTest")
    res = provider.cleanup("polished by gemini", "Clean up")
    assert res.text == "Polished by Gemini."


def test_cleanup_with_fallback_returns_raw_on_error(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cfg = AppConfig()
    cfg.cleanup.enabled = True
    cfg.cleanup.active_provider = "openai"
    secrets = SecretStore(fallback_path=tmp_path / "secrets.json", use_keyring=False)

    res = cleanup_with_fallback("raw dictated text", cfg, secrets)
    assert res.text == "raw dictated text"
    assert res.fell_back is True
    assert res.error is not None
