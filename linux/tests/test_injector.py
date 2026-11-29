"""Tests for X11/Wayland text injection and hotkey shortcut matching."""

from __future__ import annotations

import subprocess
from typing import Any

from fluidvoice_linux.config import InjectionConfig
from fluidvoice_linux.input.hotkey import matches_shortcut, parse_shortcut
from fluidvoice_linux.input.injector import TextInjector, is_terminal_window


def test_terminal_window_detection() -> None:
    cfg = InjectionConfig()
    assert is_terminal_window("gnome-terminal-server", cfg.terminal_classes) is True
    assert is_terminal_window("kitty", cfg.terminal_classes) is True
    assert is_terminal_window("firefox", cfg.terminal_classes) is False


def test_x11_injector_uses_ctrl_shift_v_for_terminals_and_restores_clipboard() -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[Any]:
        calls.append(cmd)
        if cmd[:2] == ["xdotool", "getactivewindow"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="Alacritty\n", stderr="")
        if cmd == ["xclip", "-selection", "clipboard", "-o"]:
            return subprocess.CompletedProcess(cmd, 0, stdout=b"previous clip", stderr=b"")
        return subprocess.CompletedProcess(cmd, 0, stdout=b"", stderr=b"")

    cfg = InjectionConfig(restore_clipboard=True, paste_delay_ms=10)
    injector = TextInjector(cfg, runner=fake_run, session_type="x11")
    ok = injector.inject("hello world")

    assert ok is True
    assert ["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"] in calls
    # Clipboard write called twice: once for dictated text, once to restore previous clipboard
    clip_writes = [c for c in calls if c == ["xclip", "-selection", "clipboard", "-i"]]
    assert len(clip_writes) == 2


def test_x11_injector_uses_ctrl_v_for_regular_apps() -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[Any]:
        calls.append(cmd)
        if cmd[:2] == ["xdotool", "getactivewindow"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="code\n", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout=b"", stderr=b"")

    cfg = InjectionConfig(restore_clipboard=False, paste_delay_ms=10)
    injector = TextInjector(cfg, runner=fake_run, session_type="x11")
    assert injector.inject("hello code") is True
    assert ["xdotool", "key", "--clearmodifiers", "ctrl+v"] in calls


def test_hotkey_shortcut_parsing_and_matching() -> None:
    target = parse_shortcut("ctrl+alt+space")
    assert matches_shortcut({"ctrl_l", "alt_l", "space"}, target) is True
    assert matches_shortcut({"ctrl_l", "space"}, target) is False

    right_alt = parse_shortcut("alt_r")
    assert matches_shortcut({"alt_r"}, right_alt) is True
    assert matches_shortcut({"alt_l"}, right_alt) is False
