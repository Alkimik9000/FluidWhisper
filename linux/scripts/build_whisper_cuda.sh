#!/usr/bin/env bash
set -euo pipefail

DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fluidwhisper"
WHISPER_DIR="$DATA_DIR/whisper.cpp"

mkdir -p "$DATA_DIR"

if [ ! -d "$WHISPER_DIR/.git" ]; then
    echo "Cloning whisper.cpp into $WHISPER_DIR..."
    git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git "$WHISPER_DIR"
else
    echo "Updating existing whisper.cpp in $WHISPER_DIR..."
    git -C "$WHISPER_DIR" pull --ff-only || true
fi

cd "$WHISPER_DIR"

CMAKE_ARGS=(-B build -DCMAKE_BUILD_TYPE=Release)

if command -v nvcc >/dev/null 2>&1; then
    # Detect GPU compute capability if nvidia-smi is available (e.g. GTX 1080 -> 61)
    CUDA_ARCH="${CUDA_ARCH:-}"
    if [ -z "$CUDA_ARCH" ] && command -v nvidia-smi >/dev/null 2>&1; then
        RAW_CC="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -n 1 | tr -d '. ' || true)"
        if [ -n "$RAW_CC" ]; then
            CUDA_ARCH="$RAW_CC"
        fi
    fi
    CUDA_ARCH="${CUDA_ARCH:-61}"
    echo "Building whisper.cpp with CUDA support (CMAKE_CUDA_ARCHITECTURES=$CUDA_ARCH)..."
    CMAKE_ARGS+=(-DGGML_CUDA=1 "-DCMAKE_CUDA_ARCHITECTURES=$CUDA_ARCH")
else
    echo "nvcc not found — building whisper.cpp for CPU..."
fi

cmake "${CMAKE_ARGS[@]}"
cmake --build build --target whisper-server whisper-cli -j"$(nproc)"

echo ""
echo "Build complete:"
echo "  whisper-server: $WHISPER_DIR/build/bin/whisper-server"
echo "  whisper-cli:    $WHISPER_DIR/build/bin/whisper-cli"
