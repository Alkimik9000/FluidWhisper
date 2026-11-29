"""Modern WebEngine Settings & History window matching FluidVoice's look and feel."""

from __future__ import annotations

import getpass
import json
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QFile, QIODevice, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QFileDialog, QMainWindow

from fluidvoice_linux import APP_NAME
from fluidvoice_linux.audio.recorder import list_input_devices
from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.llm.providers import build_llm_provider
from fluidvoice_linux.secrets import SecretStore
from fluidvoice_linux.storage.history import HistoryStore
from fluidvoice_linux.stt.local_whisper import LocalWhisperServerManager, discover_local_models
from fluidvoice_linux.stt.providers import build_stt_provider
from fluidvoice_linux.ui.web_ui import HTML_TEMPLATE

STT_PROVIDERS = [
    ("local_whisper", "Local Whisper (whisper.cpp CUDA / CPU)"),
    ("openai", "OpenAI Whisper / GPT-4o Transcribe"),
    ("groq", "Groq Whisper (Ultra-fast Cloud)"),
    ("deepgram", "Deepgram Nova"),
    ("gemini", "Google Gemini Audio"),
    ("custom_openai", "Custom OpenAI-Compatible STT"),
]

LLM_PROVIDERS = [
    ("openai", "OpenAI"),
    ("anthropic", "Anthropic Claude"),
    ("gemini", "Google Gemini"),
    ("groq", "Groq"),
    ("openrouter", "OpenRouter"),
    ("custom_openai", "Local / Custom OpenAI-Compatible (Ollama, LM Studio)"),
]

TAB_INDEX_MAP = {
    0: "dashboard",
    1: "stt",
    2: "cleanup",
    3: "history",
    4: "general",
}


class WebBridge(QObject):
    """QWebChannel bridge exposing FluidWhisper backend actions to the Web UI."""

    testResultReady = Signal(bool, str)
    tabRequested = Signal(str)

    def __init__(
        self,
        window: SettingsWindow,
        config: AppConfig,
        secrets: SecretStore,
        history: HistoryStore,
        server_manager: LocalWhisperServerManager,
        on_config_saved: Callable[[AppConfig], None],
    ) -> None:
        super().__init__(window)
        self._window = window
        self._config = config
        self._secrets = secrets
        self._history = history
        self._server_manager = server_manager
        self._on_config_saved = on_config_saved

    @Slot(result=str)
    def getState(self) -> str:
        stt_keys = {pid: self._secrets.get_api_key("stt", pid) for pid, _ in STT_PROVIDERS if pid != "local_whisper"}
        llm_keys = {pid: self._secrets.get_api_key("llm", pid) for pid, _ in LLM_PROVIDERS}
        return json.dumps(
            {
                "user_name": getpass.getuser().capitalize(),
                "config": self._config.model_dump(),
                "stt_keys": stt_keys,
                "llm_keys": llm_keys,
                "discovered_models": self._format_models(discover_local_models()),
                "mics": list_input_devices(),
            }
        )

    @staticmethod
    def _format_models(paths: list[Path]) -> list[dict[str, str]]:
        out = []
        for p in paths:
            try:
                mb = p.stat().st_size / (1024 * 1024)
                label = f"{p.name} ({mb:.0f} MB) — {p.parent}"
            except OSError:
                label = str(p)
            out.append({"path": str(p), "label": label})
        return out

    @Slot(str, result=str)
    def saveConfig(self, payload_json: str) -> str:
        try:
            data = json.loads(payload_json)
            new_cfg = AppConfig.model_validate(data["config"])
            for pid, val in data.get("stt_keys", {}).items():
                self._secrets.set_api_key("stt", pid, str(val))
            for pid, val in data.get("llm_keys", {}).items():
                self._secrets.set_api_key("llm", pid, str(val))
            new_cfg.save()
            self._config = new_cfg
            self._on_config_saved(new_cfg)
            return json.dumps({"ok": True, "message": "Settings saved and applied."})
        except Exception as exc:
            return json.dumps({"ok": False, "message": f"Save failed: {exc}"})

    @Slot(str, str)
    def testConnection(self, target: str, payload_json: str) -> None:
        data = json.loads(payload_json)
        cfg = AppConfig.model_validate(data["config"])
        for pid, val in data.get("stt_keys", {}).items():
            self._secrets.set_api_key("stt", pid, str(val))
        for pid, val in data.get("llm_keys", {}).items():
            self._secrets.set_api_key("llm", pid, str(val))

        def _worker() -> None:
            try:
                if target == "stt_local":
                    res = build_stt_provider(cfg, self._secrets, self._server_manager, provider_override="local_whisper").test_connection()
                elif target == "stt_cloud":
                    res = build_stt_provider(cfg, self._secrets, self._server_manager).test_connection()
                else:
                    res = build_llm_provider(cfg, self._secrets).test_connection()
                self.testResultReady.emit(res.ok, f"{res.message} ({res.latency_ms:.0f} ms)")
            except Exception as exc:
                self.testResultReady.emit(False, str(exc))

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str, result=str)
    def browseModel(self, current_path: str) -> str:
        start_dir = str(Path(current_path).parent) if current_path.strip() else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(
            self._window,
            "Select GGML Whisper Model (.bin)",
            start_dir,
            "GGML Models (*.bin);;All Files (*)",
        )
        return path or ""

    @Slot(result=str)
    def scanModels(self) -> str:
        return json.dumps(self._format_models(discover_local_models()))

    @Slot(result=str)
    def refreshMics(self) -> str:
        return json.dumps(list_input_devices())

    @Slot(str, result=str)
    def listHistory(self, query: str) -> str:
        entries = self._history.list_entries(search=query, limit=100)
        return json.dumps(
            [
                {
                    "id": e.id,
                    "created_at": e.created_at,
                    "raw_text": e.raw_text,
                    "final_text": e.final_text,
                    "stt_provider": e.stt_provider,
                    "stt_model": e.stt_model,
                    "llm_provider": e.llm_provider,
                    "total_latency_ms": e.total_latency_ms,
                }
                for e in entries
            ]
        )

    @Slot(str)
    def copyText(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)

    @Slot(result=bool)
    def clearHistory(self) -> bool:
        self._history.clear()
        return True


class SettingsWindow(QMainWindow):
    """Modern FluidVoice-style WebEngine window."""

    def __init__(
        self,
        config: AppConfig,
        secrets: SecretStore,
        history: HistoryStore,
        server_manager: LocalWhisperServerManager,
        on_config_saved: Callable[[AppConfig], None],
    ) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}")
        self.resize(940, 660)

        self._view = QWebEngineView(self)
        self._channel = QWebChannel(self._view.page())
        self._bridge = WebBridge(
            window=self,
            config=config,
            secrets=secrets,
            history=history,
            server_manager=server_manager,
            on_config_saved=on_config_saved,
        )
        self._channel.registerObject("bridge", self._bridge)
        self._view.page().setWebChannel(self._channel)
        qwc_js = ""
        qwc_file = QFile(":/qtwebchannel/qwebchannel.js")
        if qwc_file.open(QIODevice.OpenModeFlag.ReadOnly):
            qwc_js = bytes(qwc_file.readAll()).decode("utf-8", errors="replace")
            qwc_file.close()

        self._view.setHtml(
            HTML_TEMPLATE.replace("/*__QWEBCHANNEL_JS__*/", qwc_js),
            QUrl("http://localhost/"),
        )
        self.setCentralWidget(self._view)

    def show_tab(self, index: int = 0) -> None:
        tab = TAB_INDEX_MAP.get(index, "dashboard")
        self._bridge.tabRequested.emit(tab)
        self.show()
        self.raise_()
        self.activateWindow()

    def refresh_history(self) -> None:
        pass
