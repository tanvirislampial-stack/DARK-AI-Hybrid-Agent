#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
pkg update -y
pkg install -y python
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
# Remove previously installed hosted-provider SDKs from this project environment.
python -m pip uninstall -y openai anthropic google-generativeai google-genai litellm httpx || true
python -m pip install -r requirements.txt
cp .env.example .env  # Replace old cloud-provider variables with local-only settings.
echo "Local-only Python setup complete. No cloud AI SDKs are installed."
echo "Next run: bash setup-model.sh"
