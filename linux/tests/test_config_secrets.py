"""Tests for configuration persistence and secure secret storage."""

from __future__ import annotations

import stat
from pathlib import Path

from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.secrets import SecretStore


def test_config_round_trip(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig()
    cfg.stt.active_provider = "groq"
    cfg.stt.local.model_path = "/models/whisper-large-v3-turbo-F16.bin"
    cfg.cleanup.enabled = True
    cfg.cleanup.active_provider = "anthropic"
    cfg.hotkey.mode = "toggle"
    cfg.hotkey.shortcut = "ctrl+alt+space"

    cfg.save(cfg_path)
    loaded = AppConfig.load(cfg_path)

    assert loaded.stt.active_provider == "groq"
    assert loaded.stt.local.model_path == "/models/whisper-large-v3-turbo-F16.bin"
    assert loaded.cleanup.enabled is True
    assert loaded.cleanup.active_provider == "anthropic"
    assert loaded.hotkey.mode == "toggle"
    assert loaded.hotkey.shortcut == "ctrl+alt+space"


def test_secret_store_fallback_permissions_and_shared_vendor(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fallback = tmp_path / "secrets.json"
    store = SecretStore(fallback_path=fallback, use_keyring=False)

    store.set_api_key("stt", "openai", "sk-test-12345")
    assert fallback.exists()
    mode = stat.S_IMODE(fallback.stat().st_mode)
    assert mode == 0o600

    assert store.get_api_key("stt", "openai") == "sk-test-12345"
    # Shared fallback across stt/llm for the same vendor
    assert store.get_api_key("llm", "openai") == "sk-test-12345"

    # Clearing key removes it
    store.set_api_key("stt", "openai", "")
    assert store.get_api_key("stt", "openai") == ""
