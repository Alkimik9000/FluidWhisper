"""16 kHz mono PCM audio recorder with live RMS amplitude metering."""

from __future__ import annotations

import io
import threading
import wave
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import sounddevice as sd


@dataclass(slots=True)
class RecordingResult:
    wav_bytes: bytes
    duration_s: float


def list_input_devices() -> list[str]:
    """Return available audio input device names."""
    try:
        devices = sd.query_devices()
    except Exception:
        return []
    names: list[str] = []
    for dev in devices:
        if int(dev.get("max_input_channels", 0)) > 0:
            name = str(dev.get("name", "")).strip()
            if name and name not in names:
                names.append(name)
    return names


class AudioRecorder:
    """Thread-safe 16 kHz mono int16 audio recorder."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        level_callback: Callable[[float], None] | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self._level_callback = level_callback
        self._lock = threading.Lock()
        self._stream: sd.InputStream | None = None
        self._chunks: list[np.ndarray] = []
        self._recording = False

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._recording

    def start(self, device: str | None = None) -> None:
        with self._lock:
            if self._recording:
                return
            self._chunks = []
            self._recording = True

            def _callback(indata: np.ndarray, frames: int, time_info: object, status: sd.CallbackFlags) -> None:
                if not self._recording:
                    return
                copied = indata.copy()
                self._chunks.append(copied)
                if self._level_callback is not None and copied.size > 0:
                    # Normalized RMS in [0.0, 1.0]
                    rms = float(np.sqrt(np.mean(copied.astype(np.float32) ** 2)) / 32768.0)
                    level = min(1.0, rms * 8.0)
                    try:
                        self._level_callback(level)
                    except Exception:
                        pass

            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="int16",
                device=device or None,
                blocksize=512,
                callback=_callback,
            )
            self._stream.start()

    def stop(self) -> RecordingResult:
        with self._lock:
            self._recording = False
            stream = self._stream
            self._stream = None
            chunks = list(self._chunks)
            self._chunks = []

        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

        if not chunks:
            return RecordingResult(wav_bytes=b"", duration_s=0.0)

        audio = np.concatenate(chunks, axis=0)
        duration_s = float(len(audio)) / float(self.sample_rate)

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # int16
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio.tobytes())

        return RecordingResult(wav_bytes=buf.getvalue(), duration_s=duration_s)

    def cancel(self) -> None:
        with self._lock:
            self._recording = False
            stream = self._stream
            self._stream = None
            self._chunks = []

        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
