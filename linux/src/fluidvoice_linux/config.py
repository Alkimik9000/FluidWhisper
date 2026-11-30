"""Typed application configuration persisted to ~/.config/fluidvoice-linux/config.json."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from fluidvoice_linux import APP_ID


def get_config_dir(create: bool = True) -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    path = base / APP_ID
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def get_data_dir(create: bool = True) -> Path:
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    path = base / APP_ID
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


STTProviderID = Literal[
    "local_whisper",
    "openai",
    "groq",
    "deepgram",
    "gemini",
    "custom_openai",
]

LLMProviderID = Literal[
    "openai",
    "anthropic",
    "gemini",
    "groq",
    "openrouter",
    "custom_openai",
]


class PromptPreset(BaseModel):
    id: str
    name: str
    system_prompt: str


DEFAULT_PROMPT_PRESETS: list[PromptPreset] = [
    PromptPreset(
        id="default",
        name="Default Cleanup",
        system_prompt=(
            "You are a dictation cleanup assistant. Clean up the user's dictated transcript: "
            "fix punctuation, capitalization, grammar, and remove filler words (um, uh, like, you know) "
            "and false starts while preserving the exact meaning and tone. "
            "Return ONLY the cleaned text with no preamble or commentary."
        ),
    ),
    PromptPreset(
        id="email",
        name="Professional Email",
        system_prompt=(
            "Rewrite the dictated transcript as a clear, concise, professional email body. "
            "Preserve all facts and intent, fix grammar and structure into paragraphs where appropriate. "
            "Return ONLY the final text with no commentary."
        ),
    ),
    PromptPreset(
        id="technical",
        name="Code & Technical",
        system_prompt=(
            "Clean up this technical dictation. Preserve technical terms, variable names, CLI commands, "
            "and acronyms accurately. Remove filler words and fix punctuation. "
            "Return ONLY the cleaned text."
        ),
    ),
    PromptPreset(
        id="concise",
        name="Concise / Chat",
        system_prompt=(
            "Clean up this dictation into crisp, natural, concise prose suitable for chat or Slack. "
            "Remove filler words and repetition without changing the meaning. "
            "Return ONLY the cleaned text."
        ),
    ),
]


DEFAULT_TERMINAL_CLASSES: list[str] = [
    "gnome-terminal",
    "gnome-terminal-server",
    "kitty",
    "alacritty",
    "wezterm",
    "org.wezfurlong.wezterm",
    "ghostty",
    "com.mitchellh.ghostty",
    "konsole",
    "tilix",
    "terminator",
    "xfce4-terminal",
    "xterm",
    "uxterm",
    "urxvt",
    "st",
    "foot",
    "rio",
    "hyper",
    "tabby",
    "warp",
]


class HotkeyConfig(BaseModel):
    mode: Literal["push_to_talk", "toggle"] = "push_to_talk"
    shortcut: str = "ctrl+alt+space"
    audio_device: str | None = None  # None = system default


class LocalWhisperConfig(BaseModel):
    model_path: str = ""
    server_binary: str = ""  # empty = auto-detect in ~/.local/share/fluidwhisper/whisper.cpp or PATH
    use_gpu: bool = True
    threads: int = Field(default_factory=lambda: max(1, (os.cpu_count() or 4) // 2))
    port: int = 8178
    extra_args: list[str] = Field(default_factory=list)


class ProviderEndpointConfig(BaseModel):
    model: str
    base_url: str = ""


class STTConfig(BaseModel):
    active_provider: STTProviderID = "local_whisper"
    language: str = "auto"
    initial_prompt: str = ""
    local: LocalWhisperConfig = Field(default_factory=LocalWhisperConfig)
    providers: dict[str, ProviderEndpointConfig] = Field(
        default_factory=lambda: {
            "openai": ProviderEndpointConfig(
                model="gpt-4o-mini-transcribe",
                base_url="https://api.openai.com/v1",
            ),
            "groq": ProviderEndpointConfig(
                model="whisper-large-v3-turbo",
                base_url="https://api.groq.com/openai/v1",
            ),
            "deepgram": ProviderEndpointConfig(
                model="nova-3",
                base_url="https://api.deepgram.com/v1",
            ),
            "gemini": ProviderEndpointConfig(
                model="gemini-2.5-flash",
                base_url="https://generativelanguage.googleapis.com/v1beta",
            ),
            "custom_openai": ProviderEndpointConfig(
                model="whisper-1",
                base_url="http://localhost:8000/v1",
            ),
        }
    )


class AICleanupConfig(BaseModel):
    enabled: bool = False
    active_provider: LLMProviderID = "openai"
    active_prompt_id: str = "default"
    timeout_seconds: float = 25.0
    presets: list[PromptPreset] = Field(
        default_factory=lambda: [p.model_copy() for p in DEFAULT_PROMPT_PRESETS]
    )
    providers: dict[str, ProviderEndpointConfig] = Field(
        default_factory=lambda: {
            "openai": ProviderEndpointConfig(
                model="gpt-4o-mini",
                base_url="https://api.openai.com/v1",
            ),
            "anthropic": ProviderEndpointConfig(
                model="claude-3-5-haiku-latest",
                base_url="https://api.anthropic.com/v1",
            ),
            "gemini": ProviderEndpointConfig(
                model="gemini-2.5-flash",
                base_url="https://generativelanguage.googleapis.com/v1beta",
            ),
            "groq": ProviderEndpointConfig(
                model="llama-3.3-70b-versatile",
                base_url="https://api.groq.com/openai/v1",
            ),
            "openrouter": ProviderEndpointConfig(
                model="openai/gpt-4o-mini",
                base_url="https://openrouter.ai/api/v1",
            ),
            "custom_openai": ProviderEndpointConfig(
                model="llama3.2",
                base_url="http://localhost:11434/v1",
            ),
        }
    )

    def get_active_prompt(self) -> str:
        for preset in self.presets:
            if preset.id == self.active_prompt_id:
                return preset.system_prompt
        return DEFAULT_PROMPT_PRESETS[0].system_prompt


class InjectionConfig(BaseModel):
    restore_clipboard: bool = True
    paste_delay_ms: int = 75
    terminal_classes: list[str] = Field(default_factory=lambda: list(DEFAULT_TERMINAL_CLASSES))
    # When enabled, the transcript is pasted and then the send key is pressed,
    # so dictating inside a chat box submits immediately. Saying one of the
    # hold phrases at the start of the dictation keeps the text in the field
    # for review instead of sending it.
    auto_send: bool = False
    send_key: str = "Return"
    hold_prefixes: list[str] = Field(
        default_factory=lambda: ["review", "draft", "hold", "just paste", "no send"]
    )


class OverlayConfig(BaseModel):
    enabled: bool = True
    position: Literal["bottom", "top"] = "bottom"


class AppConfig(BaseModel):
    hotkey: HotkeyConfig = Field(default_factory=HotkeyConfig)
    stt: STTConfig = Field(default_factory=STTConfig)
    cleanup: AICleanupConfig = Field(default_factory=AICleanupConfig)
    injection: InjectionConfig = Field(default_factory=InjectionConfig)
    overlay: OverlayConfig = Field(default_factory=OverlayConfig)

    @classmethod
    def load(cls, path: Path | None = None) -> AppConfig:
        target = path or (get_config_dir() / "config.json")
        if not target.exists():
            return cls()
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            return cls.model_validate(raw)
        except Exception:
            return cls()

    def save(self, path: Path | None = None) -> Path:
        target = path or (get_config_dir() / "config.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return target
