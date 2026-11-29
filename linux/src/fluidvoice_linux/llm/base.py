"""Base interfaces and helpers for AI text cleanup LLM providers."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from fluidvoice_linux.stt.base import ProviderTestResult

_THINK_TAG_RE = re.compile(r"<think>.*?</think>", flags=re.IGNORECASE | re.DOTALL)


def strip_thinking_tags(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by reasoning models."""
    cleaned = _THINK_TAG_RE.sub("", text)
    return cleaned.strip()


class LLMError(RuntimeError):
    """Raised when an AI cleanup provider call fails."""


@dataclass(slots=True)
class CleanupResult:
    text: str
    provider: str
    model: str
    latency_ms: float
    fell_back: bool = False
    error: str | None = None


class LLMProvider(ABC):
    provider_id: str
    model: str

    @abstractmethod
    def cleanup(self, raw_text: str, system_prompt: str) -> CleanupResult:
        """Clean up a raw transcript using the configured system prompt."""

    @abstractmethod
    def test_connection(self) -> ProviderTestResult:
        """Verify provider credentials and endpoint reachability."""
