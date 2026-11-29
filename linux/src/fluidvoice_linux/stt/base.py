"""Base interfaces and data types for Speech-to-Text providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class STTError(RuntimeError):
    """Raised when speech-to-text transcription fails."""


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    provider: str
    model: str
    latency_ms: float
    language: str | None = None


@dataclass(slots=True)
class ProviderTestResult:
    ok: bool
    message: str
    latency_ms: float = 0.0


class STTProvider(ABC):
    provider_id: str
    model: str

    @abstractmethod
    def transcribe(
        self,
        wav_bytes: bytes,
        language: str = "auto",
        prompt: str = "",
    ) -> TranscriptionResult:
        """Transcribe 16 kHz mono WAV audio bytes into text."""

    @abstractmethod
    def test_connection(self) -> ProviderTestResult:
        """Verify provider credentials, endpoint reachability, or local model readiness."""
