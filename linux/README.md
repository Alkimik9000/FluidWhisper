# FluidWhisper (`FluidVoice-Linux`)

<p align="center">
  <img src="docs/screenshot.png" alt="FluidWhisper Dashboard" width="880" />
</p>

An open-source Linux desktop voice dictation application inspired by [altic-dev/FluidVoice](https://github.com/altic-dev/FluidVoice) (GPLv3).

## Features

- **Local GPU Speech-to-Text (`whisper.cpp` CUDA/CPU):** Load any local GGML Whisper model — including `whisper-large-v3-turbo-F16` (`ggml-large-v3-turbo.bin`) — kept warm in GPU VRAM via `whisper-server` for sub-second dictation latency.
- **Cloud Speech-to-Text Providers:** Switch seamlessly between local inference and **OpenAI**, **Groq**, **Deepgram**, **Google Gemini**, or any **Custom OpenAI-compatible** STT endpoint.
- **Optional AI Text Cleanup:** Clean up filler words, punctuation, and formatting using **OpenAI**, **Anthropic**, **Google Gemini**, **Groq**, **OpenRouter**, or local **Ollama / LM Studio**.
- **Linux Desktop Integration:** Global hotkey (Push-to-Talk or Toggle), translucent floating waveform overlay, system tray quick-switcher, smart X11/Wayland paste (automatically using `Ctrl+Shift+V` in terminals), and searchable SQLite dictation history.
- **Secure API Key Storage:** Stores provider API keys in GNOME Keyring / Secret Service (with a `0600` local fallback).

## Quickstart

### 1. Build `whisper.cpp` with CUDA (for NVIDIA GPUs such as GTX 1080)

```bash
cd /opt/repos/FluidVoice/linux
./scripts/build_whisper_cuda.sh
```

### 2. Install Python dependencies and run

```bash
uv sync --extra dev
uv run fluidwhisper
```

### 3. Select your `whisper-large-v3-turbo-F16` model

Open **Settings -> Speech-to-Text** from the system tray icon, click **Browse...** next to **Local GGML Model**, and select your downloaded `whisper-large-v3-turbo-F16` `.bin` file (or let auto-discovery find it).

## Attribution & License

Inspired by [FluidVoice](https://github.com/altic-dev/FluidVoice) by Altic. Released under the **GNU General Public License v3.0 (GPLv3)** — see [LICENSE](LICENSE).
