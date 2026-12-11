#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
MODEL_PATH="$HOME/models/dark-ai-model.gguf"
BENCH="$HOME/llama.cpp/build/bin/llama-bench"
if [ ! -s "$MODEL_PATH" ] || [ ! -x "$BENCH" ]; then
  echo "Model or llama-bench missing. Run bash setup-model.sh first."
  exit 1
fi
echo "Benchmarking prompt processing and token generation."
echo "Close other apps, keep the phone cool, and do not charge during the test if it becomes hot."
for threads in 2 4 6 8; do
  echo
  echo "===== CPU threads: $threads ====="
  "$BENCH" -m "$MODEL_PATH" -p 128 -n 64 -t "$threads"
done
echo
echo "Compare tg (token generation) results. Use the thread count with the best stable tg value, not just the highest peak."
