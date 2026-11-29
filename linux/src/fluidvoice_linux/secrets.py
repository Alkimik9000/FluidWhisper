"""Secure API key storage using GNOME Keyring / Secret Service with 0600 file fallback."""

from __future__ import annotations

import json
import os
from pathlib import Path

import keyring
from keyring.errors import KeyringError

from fluidvoice_linux import APP_ID
from fluidvoice_linux.config import get_config_dir


class SecretStore:
    """Stores provider API keys securely per (scope, provider_id)."""

    def __init__(
        self,
        service_name: str = APP_ID,
        fallback_path: Path | None = None,
        use_keyring: bool = True,
    ) -> None:
        self._service = service_name
        self._fallback_path = fallback_path or (get_config_dir() / "secrets.json")
        self._use_keyring = use_keyring

    @staticmethod
    def _key_name(scope: str, provider_id: str) -> str:
        return f"{scope}:{provider_id}"

    def _read_fallback(self) -> dict[str, str]:
        if not self._fallback_path.exists():
            return {}
        try:
            data = json.loads(self._fallback_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items()}
        except Exception:
            pass
        return {}

    def _write_fallback(self, data: dict[str, str]) -> None:
        self._fallback_path.parent.mkdir(parents=True, exist_ok=True)
        self._fallback_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.chmod(self._fallback_path, 0o600)

    def get_api_key(self, scope: str, provider_id: str) -> str:
        """Retrieve an API key for scope ('stt' or 'llm') and provider_id.

        Falls back to environment variables if not stored in keyring/file.
        """
        account = self._key_name(scope, provider_id)
        if self._use_keyring:
            try:
                val = keyring.get_password(self._service, account)
                if val:
                    return val.strip()
            except KeyringError:
                pass
            except Exception:
                pass

        fallback = self._read_fallback()
        if account in fallback and fallback[account].strip():
            return fallback[account].strip()

        # Optional shared fallback across stt/llm for the same vendor (e.g. openai, groq, gemini)
        other_scope = "llm" if scope == "stt" else "stt"
        other_account = self._key_name(other_scope, provider_id)
        if self._use_keyring:
            try:
                val = keyring.get_password(self._service, other_account)
                if val:
                    return val.strip()
            except Exception:
                pass
        if other_account in fallback and fallback[other_account].strip():
            return fallback[other_account].strip()

        # Environment variable fallback
        env_map = {
            "openai": "OPENAI_API_KEY",
            "groq": "GROQ_API_KEY",
            "deepgram": "DEEPGRAM_API_KEY",
            "gemini": "GEMINI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
        }
        env_var = env_map.get(provider_id)
        if env_var and os.environ.get(env_var):
            return os.environ[env_var].strip()
        return ""

    def set_api_key(self, scope: str, provider_id: str, api_key: str) -> None:
        account = self._key_name(scope, provider_id)
        cleaned = api_key.strip()
        stored_in_keyring = False
        if self._use_keyring:
            try:
                if cleaned:
                    keyring.set_password(self._service, account, cleaned)
                else:
                    try:
                        keyring.delete_password(self._service, account)
                    except KeyringError:
                        pass
                stored_in_keyring = True
            except Exception:
                stored_in_keyring = False

        if not stored_in_keyring:
            data = self._read_fallback()
            if cleaned:
                data[account] = cleaned
            else:
                data.pop(account, None)
            self._write_fallback(data)
