"""Main desktop application orchestrating hotkeys, audio, STT, AI cleanup, and UI."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from fluidvoice_linux import APP_NAME
from fluidvoice_linux.audio.recorder import AudioRecorder
from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.input.hotkey import GlobalHotkeyManager
from fluidvoice_linux.input.injector import TextInjector
from fluidvoice_linux.llm.providers import cleanup_with_fallback
from fluidvoice_linux.secrets import SecretStore
from fluidvoice_linux.storage.history import HistoryStore
from fluidvoice_linux.stt.local_whisper import LocalWhisperServerManager
from fluidvoice_linux.stt.providers import build_stt_provider
from fluidvoice_linux.ui.overlay import FloatingOverlay
from fluidvoice_linux.ui.settings_window import SettingsWindow
from fluidvoice_linux.ui.tray import TrayController

logger = logging.getLogger(__name__)


class FluidVoiceApp(QObject):
    """Coordinates the full Linux dictation lifecycle safely across threads."""

    sig_start_recording = Signal()
    sig_stop_recording = Signal()
    sig_cancel_recording = Signal()
    sig_audio_level = Signal(float)
    sig_overlay_state = Signal(str, str, int)
    sig_tray_state = Signal(str, str)
    sig_history_updated = Signal()

    def __init__(self, qt_app: QApplication) -> None:
        super().__init__()
        self._qt_app = qt_app
        self._qt_app.setQuitOnLastWindowClosed(False)
        self._qt_app.setApplicationName(APP_NAME)

        self._config = AppConfig.load()
        self._secrets = SecretStore()
        self._history = HistoryStore()
        self._server_manager = LocalWhisperServerManager()
        self._injector = TextInjector(self._config.injection)
        self._recorder = AudioRecorder(level_callback=lambda lvl: self.sig_audio_level.emit(lvl))

        self._overlay = FloatingOverlay(position=self._config.overlay.position)
        self._settings = SettingsWindow(
            config=self._config,
            secrets=self._secrets,
            history=self._history,
            server_manager=self._server_manager,
            on_config_saved=self._apply_config,
        )
        self._tray = TrayController(
            config=self._config,
            on_open_settings=lambda: self._settings.show_tab(0),
            on_open_history=lambda: self._settings.show_tab(3),
            on_switch_stt=self._quick_switch_stt,
            on_toggle_cleanup=self._quick_toggle_cleanup,
            on_quit=self.shutdown,
        )

        self._hotkey = GlobalHotkeyManager(
            mode=self._config.hotkey.mode,
            shortcut=self._config.hotkey.shortcut,
            on_start=lambda: self.sig_start_recording.emit(),
            on_stop=lambda: self.sig_stop_recording.emit(),
            on_cancel=lambda: self.sig_cancel_recording.emit(),
        )

        self.sig_start_recording.connect(self._on_start_recording)
        self.sig_stop_recording.connect(self._on_stop_recording)
        self.sig_cancel_recording.connect(self._on_cancel_recording)
        self.sig_audio_level.connect(self._overlay.push_level)
        self.sig_overlay_state.connect(self._on_overlay_state)
        self.sig_tray_state.connect(self._tray.set_state)
        self.sig_history_updated.connect(self._settings.refresh_history)

        self._busy = False

    def start(self, show_settings: bool = False) -> None:
        self._tray.show()
        self._hotkey.start()
        self._maybe_warmup_local_server()
        if show_settings or (
            self._config.stt.active_provider == "local_whisper" and not self._config.stt.local.model_path
        ):
            self._settings.show_tab(1)

    def shutdown(self) -> None:
        self._hotkey.stop()
        self._recorder.cancel()
        self._server_manager.stop()
        self._overlay.hide_overlay()
        self._tray.hide()
        self._qt_app.quit()

    def _apply_config(self, new_config: AppConfig) -> None:
        self._config = new_config
        self._hotkey.update(new_config.hotkey.mode, new_config.hotkey.shortcut)
        self._injector.update_config(new_config.injection)
        self._overlay.set_position(new_config.overlay.position)
        self._tray.sync_config(new_config)
        self._maybe_warmup_local_server()

    def _quick_switch_stt(self, provider_id: str) -> None:
        self._config.stt.active_provider = provider_id  # type: ignore[assignment]
        self._config.save()
        self._tray.sync_config(self._config)
        self._maybe_warmup_local_server()

    def _quick_toggle_cleanup(self, enabled: bool) -> None:
        self._config.cleanup.enabled = enabled
        self._config.save()
        self._tray.sync_config(self._config)

    def _maybe_warmup_local_server(self) -> None:
        if self._config.stt.active_provider != "local_whisper":
            return
        model_path = self._config.stt.local.model_path.strip()
        if not model_path or not Path(model_path).expanduser().is_file():
            return

        cfg_copy = self._config.stt.local.model_copy()

        def _warmup() -> None:
            try:
                self._server_manager.ensure_running(cfg_copy)
                logger.info("Local whisper-server warmed up with %s", cfg_copy.model_path)
            except Exception as exc:
                logger.warning("Local whisper-server warmup skipped: %s", exc)

        threading.Thread(target=_warmup, daemon=True).start()

    def _on_overlay_state(self, state: str, label: str, auto_hide_ms: int) -> None:
        if not self._config.overlay.enabled:
            return
        if state == "idle":
            self._overlay.hide_overlay()
        else:
            self._overlay.show_state(state, label, auto_hide_ms=auto_hide_ms)

    def _on_start_recording(self) -> None:
        if self._busy or self._recorder.is_recording:
            return
        try:
            self._recorder.start(device=self._config.hotkey.audio_device)
            self.sig_tray_state.emit("recording", "Listening...")
            self.sig_overlay_state.emit("recording", "Listening...", 0)
        except Exception as exc:
            logger.exception("Failed to start audio recording")
            self.sig_tray_state.emit("error", f"Mic error: {exc}")
            self.sig_overlay_state.emit("error", f"Mic error: {exc}", 3000)

    def _on_cancel_recording(self) -> None:
        if self._recorder.is_recording:
            self._recorder.cancel()
        self.sig_tray_state.emit("idle", "Ready")
        self.sig_overlay_state.emit("idle", "", 0)

    def _on_stop_recording(self) -> None:
        if not self._recorder.is_recording:
            return
        recording = self._recorder.stop()
        if not recording.wav_bytes or recording.duration_s < 0.15:
            self.sig_tray_state.emit("idle", "Ready")
            self.sig_overlay_state.emit("idle", "", 0)
            return

        self._busy = True
        cfg = self._config.model_copy(deep=True)
        threading.Thread(
            target=self._process_pipeline,
            args=(recording.wav_bytes, recording.duration_s, cfg),
            daemon=True,
        ).start()

    def _process_pipeline(self, wav_bytes: bytes, duration_s: float, cfg: AppConfig) -> None:
        t0 = time.perf_counter()
        try:
            stt_label = f"Transcribing ({cfg.stt.active_provider})..."
            self.sig_tray_state.emit("working", stt_label)
            self.sig_overlay_state.emit("transcribing", stt_label, 0)

            stt_provider = build_stt_provider(cfg, self._secrets, self._server_manager)
            stt_res = stt_provider.transcribe(
                wav_bytes=wav_bytes,
                language=cfg.stt.language,
                prompt=cfg.stt.initial_prompt,
            )

            raw_text = stt_res.text.strip()
            if not raw_text:
                self.sig_tray_state.emit("idle", "Ready")
                self.sig_overlay_state.emit("idle", "", 0)
                return

            final_text = raw_text
            llm_provider_used = "none"
            llm_model_used = ""

            if cfg.cleanup.enabled:
                llm_label = f"Polishing ({cfg.cleanup.active_provider})..."
                self.sig_tray_state.emit("working", llm_label)
                self.sig_overlay_state.emit("cleaning", llm_label, 0)
                cleanup_res = cleanup_with_fallback(raw_text, cfg, self._secrets)
                final_text = cleanup_res.text.strip() or raw_text
                llm_provider_used = cleanup_res.provider
                llm_model_used = cleanup_res.model
                if cleanup_res.fell_back:
                    logger.warning("AI cleanup failed, using raw transcript: %s", cleanup_res.error)

            self._injector.inject(final_text)

            total_ms = (time.perf_counter() - t0) * 1000.0
            self._history.add_entry(
                raw_text=raw_text,
                final_text=final_text,
                stt_provider=stt_res.provider,
                stt_model=stt_res.model,
                llm_provider=llm_provider_used,
                llm_model=llm_model_used,
                audio_duration_s=duration_s,
                total_latency_ms=total_ms,
            )
            self.sig_history_updated.emit()
            self.sig_tray_state.emit("idle", f"Ready ({total_ms:.0f}ms)")
            self.sig_overlay_state.emit("done", f"Done ({total_ms:.0f}ms)", 900)
        except Exception as exc:
            logger.exception("Dictation pipeline failed")
            self.sig_tray_state.emit("error", f"Error: {exc}")
            self.sig_overlay_state.emit("error", str(exc)[:60], 3500)
        finally:
            self._busy = False
