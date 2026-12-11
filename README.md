# DARK AI — OPPO F17 / Termux Starter

A local-first personal AI assistant starter for Android 12 using Termux, Python, FastAPI, SQLite, and an OpenAI-compatible API.

## Install on your phone

```bash
pkg update -y
pkg install -y git python
git clone https://github.com/tanvirislampial-stack/DARK-AI-Hybrid-Agent.git
cd DARK-AI-Hybrid-Agent
bash install.sh
```

Copy the environment template and add a newly generated private API key:

```bash
cp .env.example .env
nano .env
```

Start DARK AI with `bash start.sh`, then open http://127.0.0.1:8000 in your phone browser.

## Configuration
- CLOUD_BASE_URL: OpenAI-compatible API URL.
- CLOUD_MODEL: model identifier from your provider.
- CLOUD_API_KEY: private API key. Never commit .env.
- DARK_DB_PATH: optional SQLite database path.

Defaults are the Kitani endpoint and model previously selected for this project. Confirm model availability with your provider.

## Included
- Local web UI served only on 127.0.0.1
- Cloud chat through an OpenAI-compatible API
- SQLite chat history
- User-approved saved notes
- English + Bangla assistant personality

This is a starter, not a finished autonomous agent or APK. It does not silently control Android, access SIM data, execute arbitrary shell commands, make payments, or operate other apps. Android integrations need separate permission-based implementation.

## Security
- .env is excluded by .gitignore.
- The server binds to localhost only.
- Do not expose port 8000 to public networks.
- Rotate any API key previously pasted into a chat.


## One-tap home-screen start/stop (Termux:Widget)

Install the **Termux:Widget** add-on from the same source as your Termux installation. The add-on reads scripts from `~/.shortcuts/` and background task scripts from `~/.shortcuts/tasks/`.

After pulling the latest repository, run:

```bash
cd ~/DARK-AI-Hybrid-Agent
mkdir -p ~/.shortcuts/tasks
cp termux-widget/DARK-AI-Start ~/.shortcuts/tasks/DARK-AI-Start
cp termux-widget/DARK-AI-Stop ~/.shortcuts/tasks/DARK-AI-Stop
chmod 700 ~/.shortcuts ~/.shortcuts/tasks
chmod 700 ~/.shortcuts/tasks/DARK-AI-Start ~/.shortcuts/tasks/DARK-AI-Stop
```

Open Termux:Widget once and refresh its list. Add its widget to your Android home screen. Tap **DARK-AI-Start** to launch the local server and open the assistant in your browser. Tap **DARK-AI-Stop** to stop the server launched by that shortcut.

The shortcut binds the server to `127.0.0.1` only. Keep Termux and Termux:Widget from the same trusted installation source. Android battery management may still stop background work; disable battery optimization for Termux if the server is repeatedly killed.
