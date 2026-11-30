"""X11 and Wayland text injection via clipboard + synthetic paste."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable
from typing import Any

from fluidvoice_linux.config import InjectionConfig

logger = logging.getLogger(__name__)


def is_terminal_window(wm_class: str, terminal_classes: list[str]) -> bool:
    """Return True if the active window WM_CLASS matches a known terminal emulator."""
    cleaned = wm_class.strip().lower()
    if not cleaned:
        return False
    lowered_targets = {c.strip().lower() for c in terminal_classes}
    if cleaned in lowered_targets:
        return True
    return any(t in cleaned for t in ("terminal", "konsole", "kitty", "alacritty", "wezterm", "ghostty"))


def strip_hold_prefix(text: str, hold_prefixes: list[str]) -> tuple[str, bool]:
    """Return (text, should_send) after removing a leading hold phrase.

    Saying "review ..." (or "draft", "hold", ...) at the start of a dictation
    keeps the text in the field for review rather than submitting it. The
    phrase and any punctuation glued to it are removed from the transcript.
    """
    stripped = text.lstrip()
    if not stripped:
        return text, True

    lowered = stripped.lower()
    # Longest phrase first so "just paste" wins over a bare "paste".
    for prefix in sorted(hold_prefixes, key=len, reverse=True):
        candidate = prefix.strip().lower()
        if not candidate or not lowered.startswith(candidate):
            continue
        rest = stripped[len(candidate):]
        if rest and rest[0].isalnum():
            # e.g. "drafts" must not match "draft"
            continue
        rest = rest.lstrip(" \t,.:;-\u2013\u2014\n")
        return rest, False

    return text, True


class TextInjector:
    """Injects transcribed text into the currently focused Linux application."""

    def __init__(
        self,
        config: InjectionConfig,
        runner: Callable[..., subprocess.CompletedProcess[Any]] = subprocess.run,
        session_type: str | None = None,
    ) -> None:
        self._config = config
        self._run = runner
        self._session_type = (session_type or os.environ.get("XDG_SESSION_TYPE", "x11")).lower()

    def update_config(self, config: InjectionConfig) -> None:
        self._config = config

    def inject(self, text: str) -> bool:
        """Paste text into the active window. Returns True if paste was triggered."""
        if not text:
            return False
        text, should_send = strip_hold_prefix(text, self._config.hold_prefixes)
        if not text.strip():
            return False
        if self._session_type == "wayland":
            pasted = self._inject_wayland(text)
        else:
            pasted = self._inject_x11(text)
        if pasted and should_send and self._config.auto_send:
            self._press_send()
        return pasted

    def _press_send(self) -> bool:
        """Press the configured send key in the focused window."""
        key = self._config.send_key or "Return"
        try:
            if self._session_type == "wayland":
                if not shutil.which("wtype"):
                    logger.info("auto_send skipped: wtype not installed")
                    return False
                proc = self._run(["wtype", "-k", key], capture_output=True, timeout=2.0, check=False)
            else:
                time.sleep(max(0.05, self._config.paste_delay_ms / 1000.0))
                proc = self._run(
                    ["xdotool", "key", "--clearmodifiers", key],
                    capture_output=True,
                    timeout=2.0,
                    check=False,
                )
            return proc.returncode == 0
        except Exception as exc:
            logger.warning("auto_send key press failed: %s", exc)
            return False

    def _get_active_x11_wm_class(self) -> str:
        try:
            proc = self._run(
                ["xdotool", "getactivewindow", "getwindowclassname"],
                capture_output=True,
                text=True,
                timeout=1.5,
                check=False,
            )
            if proc.returncode == 0:
                return (proc.stdout or "").strip()
        except Exception:
            pass
        return ""

    def _read_x11_clipboard(self) -> bytes | None:
        try:
            proc = self._run(
                ["xclip", "-selection", "clipboard", "-o"],
                capture_output=True,
                timeout=1.5,
                check=False,
            )
            if proc.returncode == 0:
                return proc.stdout
        except Exception:
            pass
        return None

    def _write_x11_clipboard(self, data: bytes) -> bool:
        """Own the X11 clipboard without blocking on a pipe.

        ``xclip`` forks a child that keeps owning the selection, so passing the
        payload over a pipe (``input=``) leaves the parent waiting on a pipe
        that never closes, which surfaced as "timed out after 1.5 seconds" and
        silently dropped dictated text. Feed it from a temp file instead so the
        parent returns immediately.
        """
        path: str | None = None
        try:
            fd, path = tempfile.mkstemp(prefix="fluidwhisper-clip-")
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            with open(path, "rb") as payload:
                proc = self._run(
                    ["xclip", "-selection", "clipboard", "-i"],
                    stdin=payload,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5.0,
                    check=False,
                )
            return proc.returncode == 0
        except Exception as exc:
            logger.warning("Failed to write X11 clipboard: %s", exc)
            return False
        finally:
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass

    def _inject_x11(self, text: str) -> bool:
        previous_clip = self._read_x11_clipboard() if self._config.restore_clipboard else None
        wm_class = self._get_active_x11_wm_class()
        paste_combo = "ctrl+shift+v" if is_terminal_window(wm_class, self._config.terminal_classes) else "ctrl+v"

        if not self._write_x11_clipboard(text.encode("utf-8")):
            return False

        delay_s = max(0.01, self._config.paste_delay_ms / 1000.0)
        time.sleep(delay_s)

        pasted = False
        try:
            proc = self._run(
                ["xdotool", "key", "--clearmodifiers", paste_combo],
                capture_output=True,
                timeout=2.0,
                check=False,
            )
            pasted = proc.returncode == 0
        except Exception as exc:
            logger.warning("xdotool paste failed: %s", exc)

        if self._config.restore_clipboard and previous_clip is not None:
            time.sleep(max(0.08, delay_s))
            self._write_x11_clipboard(previous_clip)

        return pasted

    def _inject_wayland(self, text: str) -> bool:
        try:
            self._run(["wl-copy"], input=text.encode("utf-8"), capture_output=True, timeout=1.5, check=False)
        except Exception as exc:
            logger.warning("wl-copy failed: %s", exc)
            return False

        time.sleep(max(0.01, self._config.paste_delay_ms / 1000.0))

        if shutil.which("wtype"):
            proc = self._run(
                ["wtype", "-M", "ctrl", "-k", "v", "-m", "ctrl"],
                capture_output=True,
                timeout=2.0,
                check=False,
            )
            return proc.returncode == 0

        if shutil.which("ydotool"):
            proc = self._run(
                ["ydotool", "key", "29:1", "47:1", "47:0", "29:0"],
                capture_output=True,
                timeout=2.0,
                check=False,
            )
            return proc.returncode == 0

        logger.info("Text copied to Wayland clipboard (install wtype or ydotool for auto-paste).")
        return True
