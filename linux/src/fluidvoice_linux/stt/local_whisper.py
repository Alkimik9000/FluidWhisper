"""Local whisper.cpp CUDA/CPU server manager and STT provider."""

from __future__ import annotations

import atexit
import logging
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import httpx

from fluidvoice_linux.config import LocalWhisperConfig, get_data_dir
from fluidvoice_linux.stt.base import ProviderTestResult, STTError, STTProvider, TranscriptionResult

logger = logging.getLogger(__name__)


def _port_is_open(port: int, timeout: float = 0.4) -> bool:
    """True if something is already accepting TCP connections on 127.0.0.1:port."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def find_whisper_server_binary(configured: str = "") -> Path | None:
    """Locate the whisper-server executable."""
    candidates: list[Path] = []
    if configured.strip():
        candidates.append(Path(configured).expanduser())

    data_bin = get_data_dir(create=False) / "whisper.cpp" / "build" / "bin" / "whisper-server"
    candidates.append(data_bin)

    which = shutil.which("whisper-server")
    if which:
        candidates.append(Path(which))

    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def discover_local_models(extra_dirs: list[Path] | None = None) -> list[Path]:
    """Scan common Linux directories for downloaded GGML Whisper .bin models."""
    home = Path.home()
    data_dir = get_data_dir(create=False)
    search_dirs: list[Path] = [
        data_dir / "models",
        data_dir / "whisper.cpp" / "models",
        home / ".local" / "share" / "com.altic.fluidvoice.linux" / "models",
        home / ".local" / "share" / "fluidvoice",
        home / ".local" / "share" / "FluidVoice",
        home / ".cache" / "fluidvoice",
        home / ".cache" / "FluidVoice",
        home / ".cache" / "whisper",
        home / ".cache" / "whisper.cpp",
        home / ".cache" / "huggingface",
        home / "Downloads",
    ]
    if extra_dirs:
        search_dirs = list(extra_dirs) + search_dirs

    found: dict[Path, int] = {}
    for root in search_dirs:
        if not root.exists() or not root.is_dir():
            continue
        try:
            for dirpath, dirnames, filenames in os.walk(root):
                rel_depth = len(Path(dirpath).relative_to(root).parts)
                if rel_depth > 4:
                    dirnames[:] = []
                    continue
                for fname in filenames:
                    if not (fname.endswith(".bin") or fname.endswith(".gguf")):
                        continue
                    lower = fname.lower()
                    if "whisper" not in lower and not lower.startswith("ggml-"):
                        continue
                    full = Path(dirpath) / fname
                    try:
                        size = full.stat().st_size
                    except OSError:
                        continue
                    # Ignore tiny test/placeholder files (< 10 MB)
                    if size >= 10 * 1024 * 1024:
                        found[full.resolve()] = size
        except OSError:
            continue

    def _sort_key(item: tuple[Path, int]) -> tuple[int, int, str]:
        p, size = item
        name = p.name.lower()
        # Prioritize whisper-large-v3-turbo-F16 / large-v3-turbo first
        priority = 2
        if "large-v3-turbo" in name and ("f16" in name or "q" not in name):
            priority = 0
        elif "large-v3-turbo" in name:
            priority = 1
        return (priority, -size, name)

    return [p for p, _ in sorted(found.items(), key=_sort_key)]


class LocalWhisperServerManager:
    """Keeps a persistent whisper-server process warm with the selected model in GPU VRAM."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._active_signature: tuple[str, str, bool, int, int] | None = None
        atexit.register(self.stop)

    @staticmethod
    def _signature(cfg: LocalWhisperConfig, binary: Path) -> tuple[str, str, bool, int, int]:
        return (str(binary), str(Path(cfg.model_path).expanduser()), cfg.use_gpu, cfg.threads, cfg.port)

    def is_running(self) -> bool:
        with self._lock:
            return self._proc is not None and self._proc.poll() is None

    def ensure_running(self, cfg: LocalWhisperConfig, startup_timeout: float = 30.0) -> str:
        """Start (or restart if config changed) whisper-server and return its base URL."""
        model_path = Path(cfg.model_path).expanduser()
        if not cfg.model_path.strip() or not model_path.is_file():
            raise STTError(
                f"Local Whisper model not found: '{cfg.model_path}'. "
                "Select your whisper-large-v3-turbo-F16 .bin file in Settings -> Speech-to-Text."
            )

        binary = find_whisper_server_binary(cfg.server_binary)
        if binary is None:
            raise STTError(
                "whisper-server binary not found. Run ./scripts/build_whisper_cuda.sh "
                "or set the binary path in Settings -> Speech-to-Text."
            )

        sig = self._signature(cfg, binary)
        base_url = f"http://127.0.0.1:{cfg.port}"

        with self._lock:
            if self._proc is not None and self._proc.poll() is None and self._active_signature == sig:
                return base_url

            # Another instance (or an earlier launch) may already own the port.
            # Adopt it instead of spawning a second whisper-server, which would
            # double the VRAM footprint and race for the same socket.
            if _port_is_open(cfg.port):
                logger.info("Reusing existing whisper-server already listening on port %s", cfg.port)
                self._proc = None
                self._active_signature = sig
                return base_url

            self._stop_locked()

            cmd = [
                str(binary),
                "--model",
                str(model_path),
                "--host",
                "127.0.0.1",
                "--port",
                str(cfg.port),
                "--threads",
                str(max(1, cfg.threads)),
            ]
            if not cfg.use_gpu:
                cmd.append("--no-gpu")
            if cfg.extra_args:
                cmd.extend(cfg.extra_args)

            logger.info("Starting local whisper-server: %s", " ".join(cmd))
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            self._active_signature = sig

        # Poll health endpoint until server is ready or exits
        deadline = time.monotonic() + startup_timeout
        with httpx.Client(timeout=2.0) as client:
            while time.monotonic() < deadline:
                with self._lock:
                    if self._proc is not None and self._proc.poll() is not None:
                        output = ""
                        if self._proc.stdout:
                            output = self._proc.stdout.read().decode("utf-8", errors="replace")[-600:]
                        self._proc = None
                        self._active_signature = None
                        raise STTError(f"whisper-server exited during startup:\n{output}")
                try:
                    resp = client.get(f"{base_url}/")
                    if resp.status_code < 500:
                        return base_url
                except httpx.HTTPError:
                    pass
                time.sleep(0.25)

        self.stop()
        raise STTError(f"Timed out waiting for whisper-server to load {model_path.name}")

    def _stop_locked(self) -> None:
        if self._proc is None:
            return
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=2.0)
        self._proc = None
        self._active_signature = None

    def stop(self) -> None:
        with self._lock:
            self._stop_locked()


class LocalWhisperProvider(STTProvider):
    """STT provider backed by a persistent local whisper.cpp whisper-server."""

    provider_id = "local_whisper"

    def __init__(
        self,
        config: LocalWhisperConfig,
        server_manager: LocalWhisperServerManager | None = None,
        base_url_override: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._manager = server_manager or LocalWhisperServerManager()
        self._base_url_override = base_url_override
        self._client = client
        self.model = Path(config.model_path).name if config.model_path else "local-whisper"

    def _get_base_url(self) -> str:
        if self._base_url_override:
            return self._base_url_override.rstrip("/")
        return self._manager.ensure_running(self._config)

    def transcribe(
        self,
        wav_bytes: bytes,
        language: str = "auto",
        prompt: str = "",
    ) -> TranscriptionResult:
        t0 = time.perf_counter()
        base_url = self._get_base_url()

        form_data: dict[str, str] = {
            "response_format": "json",
            "temperature": "0.0",
        }
        if language and language.lower() != "auto":
            form_data["language"] = language.lower()
        if prompt.strip():
            form_data["prompt"] = prompt.strip()

        files = {"file": ("dictation.wav", wav_bytes, "audio/wav")}

        own_client = self._client is None
        client = self._client or httpx.Client(timeout=120.0)
        try:
            resp = client.post(f"{base_url}/inference", data=form_data, files=files)
            if resp.status_code >= 400:
                raise STTError(f"whisper-server HTTP {resp.status_code}: {resp.text[:300]}")
            payload = resp.json()
        except httpx.HTTPError as exc:
            raise STTError(f"Failed to reach local whisper-server: {exc}") from exc
        finally:
            if own_client:
                client.close()

        text = str(payload.get("text", "")).strip()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return TranscriptionResult(
            text=text,
            provider=self.provider_id,
            model=self.model,
            latency_ms=latency_ms,
            language=payload.get("language"),
        )

    def test_connection(self) -> ProviderTestResult:
        t0 = time.perf_counter()
        try:
            base_url = self._get_base_url()
            own_client = self._client is None
            client = self._client or httpx.Client(timeout=5.0)
            try:
                resp = client.get(f"{base_url}/")
                ok = resp.status_code < 500
            finally:
                if own_client:
                    client.close()
            latency = (time.perf_counter() - t0) * 1000.0
            if ok:
                mode = "CUDA GPU" if self._config.use_gpu else "CPU"
                return ProviderTestResult(
                    ok=True,
                    message=f"Local whisper-server ready ({self.model}, {mode}) at {base_url}",
                    latency_ms=latency,
                )
            return ProviderTestResult(ok=False, message=f"Unexpected status HTTP {resp.status_code}", latency_ms=latency)
        except Exception as exc:
            return ProviderTestResult(ok=False, message=str(exc), latency_ms=(time.perf_counter() - t0) * 1000.0)
