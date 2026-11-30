# FluidWhisper

<p align="center">
  <img src="linux/assets/fluidwhisper.svg" alt="FluidWhisper Icon" width="84" />
</p>

<p align="center">
  <strong>Low-latency Linux voice dictation powered by local CUDA Whisper &amp; pluggable cloud AI providers.</strong><br/>
  <sub>Built in Python 3.12, PySide6 (Qt WebEngine), and CUDA-accelerated <code>whisper.cpp</code> — an open-source Linux fork inspired by <a href="https://github.com/altic-dev/FluidVoice">altic-dev/FluidVoice</a>.</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/CUDA-12.0%20GPU%20Inference-76B900?logo=nvidia&logoColor=white" alt="CUDA 12.0"/>
  <img src="https://img.shields.io/badge/UI-PySide6%20%2B%20WebEngine-41CD52?logo=qt&logoColor=white" alt="PySide6"/>
  <img src="https://img.shields.io/badge/Platform-Linux%20(X11%20%2F%20Wayland)-FCC624?logo=linux&logoColor=black" alt="Linux"/>
  <img src="https://img.shields.io/badge/License-GPLv3-blue" alt="GPLv3"/>
</p>

---

## Overview

**FluidWhisper** brings fast, private, system-wide voice dictation to Linux desktops — combining **on-device GPU speech recognition** (`whisper-large-v3-turbo` running in persistent VRAM via `whisper.cpp` CUDA) with **pluggable cloud Speech-to-Text and LLM post-processing APIs** so you can switch seamlessly between local privacy and cloud models from a single interface.

---

## Screenshots

### Dashboard & Live Metrics
<p align="center">
  <img src="linux/docs/dashboard.png" alt="FluidWhisper Dashboard" width="820"/>
</p>

### Voice Engine (Local CUDA Whisper + Cloud STT Providers)
<p align="center">
  <img src="linux/docs/voice-engine.png" alt="FluidWhisper Voice Engine" width="820"/>
</p>

### AI Cleanup & Prompt Presets
<p align="center">
  <img src="linux/docs/ai-settings.png" alt="FluidWhisper AI Settings" width="820"/>
</p>

---

## Key Engineering Highlights

- **Warm-VRAM Local CUDA Inference:** Manages a persistent `whisper-server` (`whisper.cpp` compiled with `GGML_CUDA=1`) bound to `127.0.0.1`, keeping `whisper-large-v3-turbo` resident in GPU VRAM for sub-second (~785ms) dictation without per-request model reload overhead.
- **Pluggable Multi-Provider STT & LLM Architecture:**
  - **Speech-to-Text:** Local `whisper.cpp` (CUDA/CPU), **OpenAI** (`gpt-4o-mini-transcribe` / `whisper-1`), **Groq** (`whisper-large-v3-turbo`), **Deepgram** (`nova-3`), **Google Gemini** (`gemini-2.5-flash` audio), and any **Custom OpenAI-compatible** endpoint.
  - **Optional AI Text Cleanup:** **OpenAI**, **Anthropic Claude**, **Google Gemini**, **Groq**, **OpenRouter**, or local **Ollama / LM Studio**, with `<think>...</think>` reasoning-tag stripping and automatic fallback to the raw transcript if offline.
- **Hybrid Qt6 + WebEngine UI:** Combines a `QWebEngineView` + `QWebChannel` desktop interface with a native frameless translucent `QPainter` waveform overlay pill and `QSystemTrayIcon` quick-switcher.
- **Terminal-Aware Linux Text Injection:** Captures active X11 `WM_CLASS` via `xdotool` to automatically use `Ctrl+Shift+V` in terminal emulators (GNOME Terminal, Kitty, Alacritty, WezTerm, Ghostty, Konsole, etc.) and `Ctrl+V` elsewhere, while preserving and restoring the user's prior clipboard (`xclip` / `wl-copy` + `wtype`/`ydotool` Wayland fallback).
- **Secure Credential & History Persistence:** API keys stored in **GNOME Keyring / Secret Service** (with `0600` local fallback), typed Pydantic configuration (`~/.config/fluidwhisper/config.json`), and searchable SQLite dictation history (`~/.local/share/fluidwhisper/history.db`).

---

## Architecture

```mermaid
flowchart LR
    HK["Global Hotkey<br/>(pynput · Push-to-Talk / Toggle)"] --> REC["Audio Recorder<br/>(sounddevice 16 kHz PCM)"]
    REC --> OVL["Floating Overlay<br/>(PySide6 QPainter Waveform)"]
    REC --> STT{"STT Router"}
    STT -->|Local GPU| WCPP["whisper-server<br/>(whisper.cpp CUDA)"]
    STT -->|Cloud API| CSTT["OpenAI · Groq · Deepgram · Gemini · Custom"]
    WCPP --> LLM{"AI Cleanup Router"}
    CSTT --> LLM
    LLM -->|Off| INJ["Text Injector<br/>(X11 WM_CLASS + xclip/xdotool · Wayland)"]
    LLM -->|On| CLLM["OpenAI · Anthropic · Gemini · Groq · OpenRouter · Ollama"]
    CLLM --> INJ
    INJ --> HIST["SQLite History &amp; Tray UI"]
```

---

## Quickstart (Linux)

### 1. Build `whisper.cpp` with CUDA (Optional for Local GPU Inference)

```bash
cd linux
./scripts/build_whisper_cuda.sh
```

### 2. Install & Run with `uv`

```bash
cd linux
uv sync --extra dev
uv run fluidwhisper --settings
```

Or install globally into `~/.local/bin/fluidwhisper`:

```bash
uv tool install --python 3.12 --editable ./linux
fluidwhisper --settings
```

### 3. Run the Automated Test Suite

```bash
cd linux
.venv/bin/pytest -v
```

---

## Project Structure

```text
linux/
├── pyproject.toml                       # uv / hatchling package & pytest config
├── scripts/build_whisper_cuda.sh        # CUDA-enabled whisper.cpp builder
├── assets/fluidwhisper.svg              # Desktop launcher icon
├── docs/                                # UI screenshots
├── src/fluidvoice_linux/
│   ├── app.py                           # Thread-safe dictation pipeline orchestrator
│   ├── config.py                        # Pydantic config (~/.config/fluidwhisper/)
│   ├── secrets.py                       # GNOME Keyring / 0600 secret store
│   ├── audio/recorder.py                # 16 kHz mono WAV capture + RMS metering
│   ├── input/hotkey.py                  # Global Push-to-Talk / Toggle listener
│   ├── input/injector.py                # X11 WM_CLASS-aware & Wayland text injection
│   ├── stt/local_whisper.py             # Persistent CUDA whisper-server manager
│   ├── stt/providers.py                 # OpenAI, Groq, Deepgram, Gemini, Custom STT
│   ├── llm/providers.py                 # OpenAI, Anthropic, Gemini, Groq, OpenRouter, Ollama
│   ├── storage/history.py               # Searchable SQLite dictation history
│   └── ui/                              # Tray icon, floating overlay, WebEngine UI
└── tests/                               # Unit & mocked HTTP integration tests (18 passing)
```

---

## Attribution & License

- **FluidWhisper** is a Linux fork inspired by [**altic-dev/FluidVoice**](https://github.com/altic-dev/FluidVoice) (whose macOS Swift source remains in the repository root).
- Released under the **GNU General Public License v3.0 (GPLv3)** — see [LICENSE](LICENSE).
