"""Cloud and custom OpenAI-compatible Speech-to-Text providers."""

from __future__ import annotations

import base64
import time

import httpx

from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.secrets import SecretStore
from fluidvoice_linux.stt.base import ProviderTestResult, STTError, STTProvider, TranscriptionResult
from fluidvoice_linux.stt.local_whisper import LocalWhisperProvider, LocalWhisperServerManager


class OpenAICompatibleSTTProvider(STTProvider):
    """Supports OpenAI, Groq, and any Custom OpenAI-compatible /audio/transcriptions API."""

    def __init__(
        self,
        provider_id: str,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def transcribe(
        self,
        wav_bytes: bytes,
        language: str = "auto",
        prompt: str = "",
    ) -> TranscriptionResult:
        if not self.api_key and self.provider_id in ("openai", "groq"):
            raise STTError(f"Missing API key for {self.provider_id}. Add it in Settings -> Speech-to-Text.")

        t0 = time.perf_counter()
        data: dict[str, str] = {"model": self.model}
        if language and language.lower() != "auto":
            data["language"] = language.lower()
        if prompt.strip():
            data["prompt"] = prompt.strip()

        files = {"file": ("dictation.wav", wav_bytes, "audio/wav")}
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(
                f"{self.base_url}/audio/transcriptions",
                headers=self._headers(),
                data=data,
                files=files,
            )
            if resp.status_code >= 400:
                raise STTError(f"{self.provider_id} HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise STTError(f"{self.provider_id} network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        text = str(payload.get("text", "")).strip()
        return TranscriptionResult(
            text=text,
            provider=self.provider_id,
            model=self.model,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            language=payload.get("language"),
        )

    def test_connection(self) -> ProviderTestResult:
        if not self.api_key and self.provider_id in ("openai", "groq"):
            return ProviderTestResult(ok=False, message=f"Missing API key for {self.provider_id}.")
        t0 = time.perf_counter()
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=15.0)
        try:
            resp = client.get(f"{self.base_url}/models", headers=self._headers())
            latency = (time.perf_counter() - t0) * 1000.0
            if resp.status_code < 400:
                return ProviderTestResult(
                    ok=True,
                    message=f"Connected to {self.provider_id} ({self.model})",
                    latency_ms=latency,
                )
            return ProviderTestResult(
                ok=False,
                message=f"HTTP {resp.status_code}: {resp.text[:200]}",
                latency_ms=latency,
            )
        except httpx.HTTPError as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)
        finally:
            if own_client:
                client.close()


class DeepgramSTTProvider(STTProvider):
    """Deepgram /v1/listen pre-recorded audio transcription provider."""

    provider_id = "deepgram"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def transcribe(
        self,
        wav_bytes: bytes,
        language: str = "auto",
        prompt: str = "",
    ) -> TranscriptionResult:
        if not self.api_key:
            raise STTError("Missing API key for Deepgram. Add it in Settings -> Speech-to-Text.")

        t0 = time.perf_counter()
        params: dict[str, str] = {
            "model": self.model,
            "smart_format": "true",
        }
        if language and language.lower() != "auto":
            params["language"] = language.lower()
        else:
            params["detect_language"] = "true"

        headers = {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "audio/wav",
        }
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(f"{self.base_url}/listen", params=params, headers=headers, content=wav_bytes)
            if resp.status_code >= 400:
                raise STTError(f"Deepgram HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise STTError(f"Deepgram network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        channels = payload.get("results", {}).get("channels", [])
        text = ""
        detected_lang = None
        if channels:
            detected_lang = channels[0].get("detected_language")
            alts = channels[0].get("alternatives", [])
            if alts:
                text = str(alts[0].get("transcript", "")).strip()

        return TranscriptionResult(
            text=text,
            provider=self.provider_id,
            model=self.model,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            language=detected_lang,
        )

    def test_connection(self) -> ProviderTestResult:
        if not self.api_key:
            return ProviderTestResult(ok=False, message="Missing API key for Deepgram.")
        t0 = time.perf_counter()
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=15.0)
        try:
            resp = client.get(
                f"{self.base_url}/projects",
                headers={"Authorization": f"Token {self.api_key}"},
            )
            latency = (time.perf_counter() - t0) * 1000.0
            if resp.status_code < 400:
                return ProviderTestResult(ok=True, message=f"Connected to Deepgram ({self.model})", latency_ms=latency)
            return ProviderTestResult(ok=False, message=f"HTTP {resp.status_code}: {resp.text[:200]}", latency_ms=latency)
        except httpx.HTTPError as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)
        finally:
            if own_client:
                client.close()


class GeminiSTTProvider(STTProvider):
    """Google Gemini multimodal audio transcription provider."""

    provider_id = "gemini"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def transcribe(
        self,
        wav_bytes: bytes,
        language: str = "auto",
        prompt: str = "",
    ) -> TranscriptionResult:
        if not self.api_key:
            raise STTError("Missing API key for Google Gemini. Add it in Settings -> Speech-to-Text.")

        t0 = time.perf_counter()
        instruction = "Transcribe the spoken audio accurately. Output ONLY the transcript with no commentary."
        if language and language.lower() != "auto":
            instruction += f" Language hint: {language}."
        if prompt.strip():
            instruction += f" Vocabulary/context: {prompt.strip()}"

        body = {
            "contents": [
                {
                    "parts": [
                        {"text": instruction},
                        {
                            "inline_data": {
                                "mime_type": "audio/wav",
                                "data": base64.b64encode(wav_bytes).decode("ascii"),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.0},
        }
        url = f"{self.base_url}/models/{self.model}:generateContent"
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(url, params={"key": self.api_key}, json=body)
            if resp.status_code >= 400:
                raise STTError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise STTError(f"Gemini network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        text = ""
        candidates = payload.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(str(p.get("text", "")) for p in parts).strip()

        return TranscriptionResult(
            text=text,
            provider=self.provider_id,
            model=self.model,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    def test_connection(self) -> ProviderTestResult:
        if not self.api_key:
            return ProviderTestResult(ok=False, message="Missing API key for Google Gemini.")
        t0 = time.perf_counter()
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=15.0)
        try:
            resp = client.get(f"{self.base_url}/models/{self.model}", params={"key": self.api_key})
            latency = (time.perf_counter() - t0) * 1000.0
            if resp.status_code < 400:
                return ProviderTestResult(ok=True, message=f"Connected to Gemini ({self.model})", latency_ms=latency)
            return ProviderTestResult(ok=False, message=f"HTTP {resp.status_code}: {resp.text[:200]}", latency_ms=latency)
        except httpx.HTTPError as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)
        finally:
            if own_client:
                client.close()


def build_stt_provider(
    config: AppConfig,
    secrets: SecretStore,
    server_manager: LocalWhisperServerManager | None = None,
    provider_override: str | None = None,
) -> STTProvider:
    """Instantiate the configured STTProvider."""
    pid = provider_override or config.stt.active_provider
    if pid == "local_whisper":
        return LocalWhisperProvider(config.stt.local, server_manager=server_manager)

    endpoint = config.stt.providers.get(pid)
    if endpoint is None:
        raise STTError(f"Unknown STT provider: {pid}")

    api_key = secrets.get_api_key("stt", pid)
    if pid == "deepgram":
        return DeepgramSTTProvider(endpoint.base_url, endpoint.model, api_key)
    if pid == "gemini":
        return GeminiSTTProvider(endpoint.base_url, endpoint.model, api_key)
    return OpenAICompatibleSTTProvider(pid, endpoint.base_url, endpoint.model, api_key)
