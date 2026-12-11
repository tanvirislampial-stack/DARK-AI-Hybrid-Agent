#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
PID_FILE="$HOME/.sopno-llama.pid"
if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE")"
  if kill -0 "$PID" 2>/dev/null; then
    kill "$PID"
    echo "Stopped Sopno local model server (PID $PID)."
  else
    echo "Sopno local model server is not running."
  fi
  rm -f "$PID_FILE"
else
  echo "No Sopno model PID file found."
fi
