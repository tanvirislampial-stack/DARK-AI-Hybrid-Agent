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


## KaliGPT cybersecurity learning mode

DARK AI includes a **KaliGPT mode** in the chat screen, inspired by the upstream [HackerX / KaliGPT](https://github.com/SudoHopeX/KaliGPT) project by **Krishna Dwivedi | SudoHopeX**. Select it from the Assistant mode menu to get focused help with Kali Linux/Termux, Linux administration, networking, Nmap, Wireshark, Burp Suite, Metasploit concepts, and defensive security labs.

The upstream repository is linked into this project as a Git submodule at `vendor/KaliGPT` (branch `hackerx`). Fetch it on your phone with `git submodule update --init --recursive`. DARK AI's in-app mode is a prompt-based integration; it does **not** execute the upstream CLI, install Kali Linux, or expose arbitrary terminal execution. For the original CLI and its own installation instructions, see the [upstream README](https://github.com/SudoHopeX/KaliGPT/blob/hackerx/README.md). The upstream project has its own license: [SudoHopeX Non-Commercial Software License](https://github.com/SudoHopeX/KaliGPT/blob/hackerx/LICENSE). This DARK AI integration does not redistribute its source code. Follow the upstream license if you separately install or modify it.

Use cybersecurity features only on systems you own or have explicit permission to test. Prefer isolated training labs and non-destructive commands.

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

## Android App Manager (authorized Wireless ADB)

The web UI includes an ADB-backed app manager. First connect the phone to itself through Android 12 Wireless debugging from Termux:

```bash
adb pair PHONE_IP:PAIRING_PORT
adb connect PHONE_IP:CONNECTION_PORT
adb devices
```

The connection must show one device with state `device`. Keep Wireless debugging enabled while using the manager. Then update the project and restart:

```bash
cd ~/DARK-AI-Hybrid-Agent
git pull
bash start.sh
```

Open `http://127.0.0.1:8000` and use **Android App Manager**.

Included features:
- Inventory of installed user and system packages.
- Package metadata and permission-declaration inspection (not private app data).
- Launch third-party apps.
- Install APKs from `/storage/emulated/0/Download`.
- Enable, disable, or uninstall third-party apps after confirmation.
- Local SQLite action audit log.

Safety boundaries:
- System packages are inventory-only and cannot be changed by this module.
- No arbitrary shell-command endpoint is exposed.
- No access to another app's private files, databases, credentials, or tokens.
- No patching or rewriting installed APK code. For an app you own or are authorized to modify, work on a separate APK copy, rebuild it, sign it with an authorized key, and install it as an update only when Android accepts the signing identity.
- Wireless ADB is powerful debugging access, not root. This project does not root the phone or bypass Android app sandboxing.
- Keep the server bound to localhost and disable Wireless debugging when not needed. Do not expose this control panel to a network or the public internet.
