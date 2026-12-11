#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

MODEL_REPO="HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive"
MODEL_FILE="Qwen3.5-4B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf"
MODEL_DIR="$HOME/models"
MODEL_PATH="$MODEL_DIR/sopno-model.gguf"
LLAMA_DIR="$HOME/llama.cpp"
LLAMA_BIN="$LLAMA_DIR/build/bin/llama-server"

echo "[1/4] Installing Termux build tools..."
pkg update -y
pkg install -y git cmake clang make curl python libandroid-spawn

ARCH="$(uname -m)"
if [ "$ARCH" != "aarch64" ]; then
  echo "This build expects 64-bit ARM Android (aarch64). Detected: $ARCH"
  exit 1
fi

echo "[2/4] Building the latest llama.cpp for ARM..."
if [ ! -d "$LLAMA_DIR/.git" ]; then
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git "$LLAMA_DIR"
else
  git -C "$LLAMA_DIR" pull --ff-only
fi
cmake -S "$LLAMA_DIR" -B "$LLAMA_DIR/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=ON \
  -DGGML_CPU_KLEIDIAI=ON \
  -DGGML_OPENMP=OFF
cmake --build "$LLAMA_DIR/build" --target llama-server llama-bench -j 2

echo "[3/4] Preparing Sopno's Q4_K_M model..."
mkdir -p "$MODEL_DIR"
MODEL_URL="https://huggingface.co/$MODEL_REPO/resolve/main/$MODEL_FILE"
MODEL_BYTES=0
if [ -f "$MODEL_PATH" ]; then MODEL_BYTES="$(wc -c < "$MODEL_PATH" | tr -d ' ')"; fi
if [ "$MODEL_BYTES" -lt 2500000000 ]; then
  echo "[4/4] Downloading/resuming Q4_K_M model (about 2.71 GB)..."
  echo "Use Wi-Fi, keep Termux open, and keep the phone cool."
  curl -L --fail --retry 5 --retry-delay 3 --continue-at - "$MODEL_URL" -o "$MODEL_PATH"
else
  echo "Sopno model file already exists: $MODEL_PATH"
fi

MODEL_BYTES="$(wc -c < "$MODEL_PATH" | tr -d ' ')"
if [ "$MODEL_BYTES" -lt 2500000000 ]; then
  echo "Model download is incomplete. Run bash setup-model.sh again to resume it."
  exit 1
fi

echo
echo "Sopno model setup complete."
echo "Model: $MODEL_PATH"
echo "Engine: $LLAMA_BIN"
echo "Benchmark: $LLAMA_DIR/build/bin/llama-bench"
echo "Next: bash start.sh"
