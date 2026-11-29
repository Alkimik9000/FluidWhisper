"""Tests for local whisper-server and cloud STT providers."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from fluidvoice_linux.config import LocalWhisperConfig
from fluidvoice_linux.stt.base import STTError
from fluidvoice_linux.stt.local_whisper import LocalWhisperProvider, discover_local_models
from fluidvoice_linux.stt.providers import (
    DeepgramSTTProvider,
    GeminiSTTProvider,
    OpenAICompatibleSTTProvider,
)


def test_discover_local_models_prioritizes_turbo_f16(tmp_path: Path) -> None:
    base_model = tmp_path / "ggml-base.en.bin"
    turbo_f16 = tmp_path / "ggml-large-v3-turbo-f16.bin"
    tiny_file = tmp_path / "ggml-tiny-invalid.bin"

    # Write > 10MB sparse files for valid models
    with base_model.open("wb") as f:
        f.truncate(15 * 1024 * 1024)
    with turbo_f16.open("wb") as f:
        f.truncate(20 * 1024 * 1024)
    tiny_file.write_bytes(b"too-small")

    models = discover_local_models(extra_dirs=[tmp_path])
    resolved = [m.name for m in models]
    assert "ggml-large-v3-turbo-f16.bin" in resolved
    assert "ggml-base.en.bin" in resolved
    assert "ggml-tiny-invalid.bin" not in resolved
    assert resolved.index("ggml-large-v3-turbo-f16.bin") < resolved.index("ggml-base.en.bin")


@respx.mock
def test_local_whisper_provider_transcribe_and_test() -> None:
    respx.post("http://127.0.0.1:8178/inference").mock(
        return_value=httpx.Response(200, json={"text": "  hello from local turbo f16  "})
    )
    respx.get("http://127.0.0.1:8178/").mock(return_value=httpx.Response(200, text="ok"))

    cfg = LocalWhisperConfig(model_path="/models/whisper-large-v3-turbo-F16.bin", use_gpu=True)
    provider = LocalWhisperProvider(cfg, base_url_override="http://127.0.0.1:8178")

    res = provider.transcribe(b"RIFFfakewav", language="en")
    assert res.text == "hello from local turbo f16"
    assert res.provider == "local_whisper"
    assert res.model == "whisper-large-v3-turbo-F16.bin"

    test_res = provider.test_connection()
    assert test_res.ok is True
    assert "CUDA GPU" in test_res.message


@respx.mock
def test_openai_compatible_stt_provider() -> None:
    route = respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        return_value=httpx.Response(200, json={"text": "fast groq transcript"})
    )
    provider = OpenAICompatibleSTTProvider(
        provider_id="groq",
        base_url="https://api.groq.com/openai/v1",
        model="whisper-large-v3-turbo",
        api_key="gsk_test",
    )
    res = provider.transcribe(b"RIFFfakewav", language="auto")
    assert res.text == "fast groq transcript"
    assert route.called
    assert route.calls.last.request.headers["Authorization"] == "Bearer gsk_test"


@respx.mock
def test_deepgram_stt_provider() -> None:
    respx.post("https://api.deepgram.com/v1/listen").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": {
                    "channels": [
                        {
                            "detected_language": "en",
                            "alternatives": [{"transcript": "deepgram nova transcript"}],
                        }
                    ]
                }
            },
        )
    )
    provider = DeepgramSTTProvider("https://api.deepgram.com/v1", "nova-3", "dg_key")
    res = provider.transcribe(b"RIFFfakewav")
    assert res.text == "deepgram nova transcript"
    assert res.language == "en"


@respx.mock
def test_gemini_stt_provider() -> None:
    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent").mock(
        return_value=httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "gemini audio transcript"}]}}]},
        )
    )
    provider = GeminiSTTProvider(
        "https://generativelanguage.googleapis.com/v1beta",
        "gemini-2.5-flash",
        "AIzaTest",
    )
    res = provider.transcribe(b"RIFFfakewav")
    assert res.text == "gemini audio transcript"


def test_missing_api_key_raises_clear_error() -> None:
    provider = OpenAICompatibleSTTProvider("openai", "https://api.openai.com/v1", "whisper-1", "")
    with pytest.raises(STTError, match="Missing API key"):
        provider.transcribe(b"RIFFfakewav")
