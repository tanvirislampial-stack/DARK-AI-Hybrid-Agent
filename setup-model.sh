#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

MODEL_REPO="mradermacher/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic-GGUF"
MODEL_DIR="$HOME/models"
MODEL_PATH="$MODEL_DIR/dark-ai-model.gguf"
LLAMA_DIR="$HOME/llama.cpp"
LLAMA_BIN="$LLAMA_DIR/build/bin/llama-server"

echo "[1/4] Installing Termux build tools..."
pkg update -y
pkg install -y git cmake clang make curl python libandroid-spawn

ARCH="$(uname -m)"
if [ "$ARCH" != "aarch64" ]; then
  echo "This optimized build expects a 64-bit ARM Android environment (aarch64). Detected: $ARCH"
  exit 1
fi

echo "[2/4] Building llama.cpp with ARM KleidiAI CPU kernels..."
if [ ! -x "$LLAMA_BIN" ]; then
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
else
  echo "llama.cpp server already built: $LLAMA_BIN"
fi

echo "[3/4] Finding the Q4_K_S file on Hugging Face..."
mkdir -p "$MODEL_DIR"
MODEL_URL="$(python - "$MODEL_REPO" <<'PY'
import json
import sys
import urllib.parse
import urllib.request

repo = sys.argv[1]
api = f"https://huggingface.co/api/models/{repo}/tree/main?recursive=true&expand=false"
request = urllib.request.Request(api, headers={"User-Agent": "DARK-AI-Termux/1.0"})
with urllib.request.urlopen(request, timeout=60) as response:
    entries = json.load(response)
files = [item["path"] for item in entries if item.get("type") == "file" and item["path"].endswith("Q4_K_S.gguf")]
if not files:
    raise SystemExit("Could not find a Q4_K_S GGUF file in the model repository.")
name = sorted(files)[0]
print(f"https://huggingface.co/{repo}/resolve/main/{urllib.parse.quote(name, safe='/')}")
PY
)"

MODEL_BYTES=0
if [ -f "$MODEL_PATH" ]; then MODEL_BYTES="$(wc -c < "$MODEL_PATH" | tr -d ' ')"; fi
if [ "$MODEL_BYTES" -lt 2400000000 ]; then
  echo "[4/4] Downloading/resuming Q4_K_S model (about 2.63 GB)..."
  echo "Use Wi-Fi, keep Termux open, and keep the phone cool."
  curl -L --fail --retry 5 --retry-delay 3 --continue-at - "$MODEL_URL" -o "$MODEL_PATH"
else
  echo "Model file already exists: $MODEL_PATH"
fi

MODEL_BYTES="$(wc -c < "$MODEL_PATH" | tr -d ' ')"
if [ "$MODEL_BYTES" -lt 2400000000 ]; then
  echo "Model download is incomplete. Run bash setup-model.sh again to resume it."
  exit 1
fi

echo
echo "Setup complete."
echo "Model: $MODEL_PATH"
echo "Engine: $LLAMA_BIN"
echo "Benchmark: $LLAMA_DIR/build/bin/llama-bench"
echo "Next: bash start.sh"
