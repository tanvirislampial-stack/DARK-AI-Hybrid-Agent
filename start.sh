#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || { echo "Run bash install.sh first."; exit 1; }
[ -f .env ] || cp .env.example .env
. .venv/bin/activate
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
