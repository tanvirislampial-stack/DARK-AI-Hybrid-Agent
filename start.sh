#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || { echo "Run bash install.sh first."; exit 1; }

MODEL_PATH="$HOME/models/sopno-model.gguf"
LLAMA_SERVER="$HOME/llama.cpp/build/bin/llama-server"
LLAMA_LOG="$HOME/.sopno-llama.log"
LLAMA_PID="$HOME/.sopno-llama.pid"

if [ ! -s "$MODEL_PATH" ] || [ ! -x "$LLAMA_SERVER" ]; then
  echo "Sopno's local model is not installed yet."
  echo "Run: bash setup-model.sh"
  exit 1
fi

if [ -f "$LLAMA_PID" ] && kill -0 "$(cat "$LLAMA_PID")" 2>/dev/null; then
  if ! curl -fsS http://127.0.0.1:8081/health >/dev/null 2>&1; then
    echo "A previous llama-server process exists but is not responding. Run bash stop-model.sh and retry."
    exit 1
  fi
else
  echo "Starting Sopno with memory-conscious CPU settings..."
  nohup "$LLAMA_SERVER" \
    --model "$MODEL_PATH" \
    --alias sopno-local \
    --host 127.0.0.1 \
    --port 8081 \
    --ctx-size 1536 \
    --threads 4 \
    --threads-batch 4 \
    --batch-size 64 \
    --ubatch-size 32 \
    --cache-type-k q8_0 \
    --cache-type-v q8_0 \
    --parallel 1 \
    --n-gpu-layers 0 \
    >"$LLAMA_LOG" 2>&1 &
  echo $! > "$LLAMA_PID"

  ready=0
  for _ in $(seq 1 240); do
    if curl -fsS http://127.0.0.1:8081/health >/dev/null 2>&1; then
      ready=1
      break
    fi
    if ! kill -0 "$(cat "$LLAMA_PID")" 2>/dev/null; then
      break
    fi
    sleep 1
  done
  if [ "$ready" -ne 1 ]; then
    echo "llama-server did not become ready. Recent log:"
    tail -n 60 "$LLAMA_LOG" || true
    exit 1
  fi
fi

echo "Sopno local model ready at http://127.0.0.1:8081"
echo "Sopno assistant UI: http://127.0.0.1:8000"
. .venv/bin/activate
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
