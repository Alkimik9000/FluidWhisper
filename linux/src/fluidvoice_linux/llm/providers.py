"""LLM cleanup providers: OpenAI, Anthropic, Gemini, Groq, OpenRouter, and Custom/Local."""

from __future__ import annotations

import time

import httpx

from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.llm.base import CleanupResult, LLMError, LLMProvider, strip_thinking_tags
from fluidvoice_linux.secrets import SecretStore
from fluidvoice_linux.stt.base import ProviderTestResult


class OpenAICompatibleLLMProvider(LLMProvider):
    """Supports OpenAI, Groq, OpenRouter, Ollama, LM Studio, and Custom OpenAI-compatible APIs."""

    def __init__(
        self,
        provider_id: str,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 25.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if self.provider_id == "openrouter":
            headers["X-Title"] = "FluidVoice-Linux"
        return headers

    def cleanup(self, raw_text: str, system_prompt: str) -> CleanupResult:
        if not self.api_key and self.provider_id in ("openai", "groq", "openrouter"):
            raise LLMError(f"Missing API key for {self.provider_id}. Add it in Settings -> AI Cleanup.")

        t0 = time.perf_counter()
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": raw_text},
            ],
            "temperature": 0.1,
        }
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(f"{self.base_url}/chat/completions", headers=self._headers(), json=body)
            if resp.status_code >= 400:
                raise LLMError(f"{self.provider_id} HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"{self.provider_id} network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        choices = payload.get("choices", [])
        content = ""
        if choices:
            content = str(choices[0].get("message", {}).get("content", ""))
        cleaned = strip_thinking_tags(content) or raw_text

        return CleanupResult(
            text=cleaned,
            provider=self.provider_id,
            model=self.model,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    def test_connection(self) -> ProviderTestResult:
        if not self.api_key and self.provider_id in ("openai", "groq", "openrouter"):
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
            return ProviderTestResult(ok=False, message=f"HTTP {resp.status_code}: {resp.text[:200]}", latency_ms=latency)
        except httpx.HTTPError as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)
        finally:
            if own_client:
                client.close()


class AnthropicLLMProvider(LLMProvider):
    """Anthropic Messages API provider."""

    provider_id = "anthropic"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 25.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

    def cleanup(self, raw_text: str, system_prompt: str) -> CleanupResult:
        if not self.api_key:
            raise LLMError("Missing API key for Anthropic. Add it in Settings -> AI Cleanup.")

        t0 = time.perf_counter()
        body = {
            "model": self.model,
            "max_tokens": 2048,
            "system": system_prompt,
            "messages": [{"role": "user", "content": raw_text}],
        }
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(f"{self.base_url}/messages", headers=self._headers(), json=body)
            if resp.status_code >= 400:
                raise LLMError(f"Anthropic HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Anthropic network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        blocks = payload.get("content", [])
        text = "".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")
        cleaned = strip_thinking_tags(text) or raw_text

        return CleanupResult(
            text=cleaned,
            provider=self.provider_id,
            model=self.model,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    def test_connection(self) -> ProviderTestResult:
        if not self.api_key:
            return ProviderTestResult(ok=False, message="Missing API key for Anthropic.")
        t0 = time.perf_counter()
        try:
            res = self.cleanup("hello world", "Reply with ONLY: OK")
            return ProviderTestResult(
                ok=True,
                message=f"Connected to Anthropic ({self.model}): {res.text[:40]}",
                latency_ms=res.latency_ms,
            )
        except Exception as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)


class GeminiLLMProvider(LLMProvider):
    """Google Gemini REST API cleanup provider."""

    provider_id = "gemini"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        timeout: float = 25.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._client = client

    def cleanup(self, raw_text: str, system_prompt: str) -> CleanupResult:
        if not self.api_key:
            raise LLMError("Missing API key for Google Gemini. Add it in Settings -> AI Cleanup.")

        t0 = time.perf_counter()
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": raw_text}]}],
            "generationConfig": {"temperature": 0.1},
        }
        url = f"{self.base_url}/models/{self.model}:generateContent"
        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(url, params={"key": self.api_key}, json=body)
            if resp.status_code >= 400:
                raise LLMError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Gemini network error: {exc}") from exc
        finally:
            if own_client:
                client.close()

        text = ""
        candidates = payload.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(str(p.get("text", "")) for p in parts)
        cleaned = strip_thinking_tags(text) or raw_text

        return CleanupResult(
            text=cleaned,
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


def build_llm_provider(
    config: AppConfig,
    secrets: SecretStore,
    provider_override: str | None = None,
) -> LLMProvider:
    """Instantiate the configured LLM cleanup provider."""
    pid = provider_override or config.cleanup.active_provider
    endpoint = config.cleanup.providers.get(pid)
    if endpoint is None:
        raise LLMError(f"Unknown LLM provider: {pid}")

    api_key = secrets.get_api_key("llm", pid)
    timeout = config.cleanup.timeout_seconds
    if pid == "anthropic":
        return AnthropicLLMProvider(endpoint.base_url, endpoint.model, api_key, timeout=timeout)
    if pid == "gemini":
        return GeminiLLMProvider(endpoint.base_url, endpoint.model, api_key, timeout=timeout)
    return OpenAICompatibleLLMProvider(pid, endpoint.base_url, endpoint.model, api_key, timeout=timeout)


def cleanup_with_fallback(
    raw_text: str,
    config: AppConfig,
    secrets: SecretStore,
) -> CleanupResult:
    """Run AI cleanup if enabled, falling back to raw_text cleanly on any error."""
    if not config.cleanup.enabled or not raw_text.strip():
        return CleanupResult(text=raw_text, provider="none", model="", latency_ms=0.0)

    try:
        provider = build_llm_provider(config, secrets)
        return provider.cleanup(raw_text, config.cleanup.get_active_prompt())
    except Exception as exc:
        return CleanupResult(
            text=raw_text,
            provider=config.cleanup.active_provider,
            model="",
            latency_ms=0.0,
            fell_back=True,
            error=str(exc),
        )
