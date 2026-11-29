"""Global hotkey listener supporting Push-to-Talk and Toggle modes."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, Literal

_ALIASES: dict[str, str] = {
    "control": "ctrl",
    "ctrl_l": "ctrl_l",
    "ctrl_r": "ctrl_r",
    "alt_l": "alt_l",
    "alt_r": "alt_r",
    "alt_gr": "alt_r",
    "option": "alt",
    "shift_l": "shift_l",
    "shift_r": "shift_r",
    "cmd": "super",
    "meta": "super",
    "win": "super",
    "super_l": "super",
    "super_r": "super",
    "return": "enter",
    "escape": "esc",
}

_GENERIC_MODIFIER_MAP: dict[str, str] = {
    "ctrl_l": "ctrl",
    "ctrl_r": "ctrl",
    "alt_l": "alt",
    "alt_r": "alt",
    "shift_l": "shift",
    "shift_r": "shift",
}


def parse_shortcut(shortcut: str) -> frozenset[str]:
    """Parse a shortcut string like 'alt_r' or 'ctrl+alt+space' into normalized tokens."""
    tokens: set[str] = set()
    for part in shortcut.lower().split("+"):
        cleaned = part.strip()
        if not cleaned:
            continue
        tokens.add(_ALIASES.get(cleaned, cleaned))
    return frozenset(tokens) if tokens else frozenset({"alt_r"})


def normalize_pynput_key(key: Any) -> str | None:
    """Convert a pynput key event into a normalized token string."""
    name = getattr(key, "name", None)
    if isinstance(name, str) and name:
        lower = name.lower()
        return _ALIASES.get(lower, lower)
    char = getattr(key, "char", None)
    if isinstance(char, str) and char:
        return char.lower()
    return None


def matches_shortcut(pressed: set[str], target: frozenset[str]) -> bool:
    """Return True if all tokens in target are currently pressed (handling generic modifiers)."""
    if not target:
        return False
    expanded = set(pressed)
    for k in pressed:
        generic = _GENERIC_MODIFIER_MAP.get(k)
        if generic:
            expanded.add(generic)
    return target.issubset(expanded)


class GlobalHotkeyManager:
    """Listens globally for the configured dictation shortcut."""

    def __init__(
        self,
        mode: Literal["push_to_talk", "toggle"],
        shortcut: str,
        on_start: Callable[[], None],
        on_stop: Callable[[], None],
        on_cancel: Callable[[], None],
    ) -> None:
        self._lock = threading.Lock()
        self._mode = mode
        self._target = parse_shortcut(shortcut)
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_cancel = on_cancel
        self._pressed: set[str] = set()
        self._active = False
        self._combo_latched = False
        self._listener: Any = None

    def update(self, mode: Literal["push_to_talk", "toggle"], shortcut: str) -> None:
        with self._lock:
            self._mode = mode
            self._target = parse_shortcut(shortcut)
            self._pressed.clear()
            self._active = False
            self._combo_latched = False

    def start(self) -> None:
        from pynput import keyboard

        with self._lock:
            if self._listener is not None:
                return
            self._listener = keyboard.Listener(
                on_press=self._handle_press,
                on_release=self._handle_release,
            )
            self._listener.start()

    def stop(self) -> None:
        with self._lock:
            listener = self._listener
            self._listener = None
            self._pressed.clear()
            self._active = False
            self._combo_latched = False
        if listener is not None:
            listener.stop()

    def _handle_press(self, key: Any) -> None:
        token = normalize_pynput_key(key)
        if not token:
            return

        action: str | None = None
        with self._lock:
            if token == "esc" and self._active:
                self._active = False
                self._combo_latched = False
                action = "cancel"
            else:
                self._pressed.add(token)
                if matches_shortcut(self._pressed, self._target) and not self._combo_latched:
                    self._combo_latched = True
                    if self._mode == "push_to_talk":
                        if not self._active:
                            self._active = True
                            action = "start"
                    else:
                        if not self._active:
                            self._active = True
                            action = "start"
                        else:
                            self._active = False
                            action = "stop"

        if action == "start":
            self._on_start()
        elif action == "stop":
            self._on_stop()
        elif action == "cancel":
            self._on_cancel()

    def _handle_release(self, key: Any) -> None:
        token = normalize_pynput_key(key)
        if not token:
            return

        action: str | None = None
        with self._lock:
            self._pressed.discard(token)
            if not matches_shortcut(self._pressed, self._target):
                self._combo_latched = False
                if self._mode == "push_to_talk" and self._active:
                    self._active = False
                    action = "stop"

        if action == "stop":
            self._on_stop()
