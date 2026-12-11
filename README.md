# DARK AI — Local GGUF edition for OPPO F17 / Termux

DARK AI is a local-first personal assistant for Android 12 using Termux, FastAPI, SQLite, llama.cpp, and a GGUF language model. The default model is **DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic**, downloaded from Hugging Face and run on the phone.

## Device target

- Device: OPPO F17, 6 GB RAM / 128 GB storage
- Android: 12
- Runtime: CPU-only llama.cpp through Termux
- Quantization: Q4_K_S (about 2.63 GB)
- Context: 2,048 tokens by default to limit memory use

The GGUF file size is not the full runtime memory requirement. Android, Termux, the model runtime, and the context cache all need RAM. Close other apps before first launch. Actual speed and stability depend on available memory, thermal state, and CPU load. If Android kills Termux or the model fails to load, reduce context or use a smaller quantization.

## Install on the phone

In Termux:

```bash
pkg update -y
pkg install -y git python
git clone https://github.com/tanvirislampial-stack/DARK-AI-Hybrid-Agent.git
cd DARK-AI-Hybrid-Agent
bash install.sh
bash setup-model.sh
```

The model setup script:
1. Installs Termux build tools.
2. Builds llama.cpp for the phone's CPU.
3. Finds the Q4_K_S GGUF file in the specified Hugging Face repository.
4. Downloads it to `$HOME/models/dark-ai-model.gguf`.

The model download is about 2.63 GB. The llama.cpp source build also needs additional temporary storage. Use Wi-Fi, keep Termux open, and make sure several GB of free storage are available.

Start DARK AI:

```bash
bash start.sh
```

Then open http://127.0.0.1:8000 in the phone browser. To stop the model runtime, open another Termux session and run `bash stop-model.sh`. Stop the FastAPI server with Ctrl+C in the session running `bash start.sh`.

## Model source

- Model: https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic-GGUF
- Runtime: https://github.com/ggml-org/llama.cpp
- Downloaded quant: Q4_K_S
- No hosted inference provider or cloud API key is used.

The first setup and model download need internet access. Once the GGUF file and llama.cpp binary are installed, chat inference runs locally on the phone and can work offline.

## Configuration

`.env` supports:
- `DARK_DB_PATH`: SQLite database path.
- `LOCAL_LLM_URL`: local llama.cpp OpenAI-compatible endpoint (default `http://127.0.0.1:8081/v1`).
- `LOCAL_LLM_MODEL`: local model alias (default `dark-local`).

Old `CLOUD_BASE_URL`, `CLOUD_MODEL`, and `CLOUD_API_KEY` settings are no longer used. Remove those entries from your local `.env` file.

## Included

- Local web UI served only on 127.0.0.1
- Local GGUF inference through llama.cpp
- SQLite chat history
- User-approved saved notes
- English + Bangla assistant personality
- Authorized Wireless ADB App Manager

This is a local assistant starter, not a finished autonomous agent or native APK. It does not silently control Android, access SIM data, execute arbitrary shell commands, make payments, or operate other apps.

## Android App Manager

First connect the phone to itself through Android 12 Wireless debugging from Termux:

```bash
adb pair PHONE_IP:PAIRING_PORT
adb connect PHONE_IP:CONNECTION_PORT
adb devices
```

The connection must show one device with state `device`. Then use **Android App Manager** in the local DARK AI web UI.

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
- No patching or rewriting installed APK code.
- Wireless ADB is debugging access, not root. This project does not root the phone or bypass Android app sandboxing.
- Keep the server bound to localhost and disable Wireless debugging when not needed.
