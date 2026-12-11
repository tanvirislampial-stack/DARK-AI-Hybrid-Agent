# Sopno (স্বপ্ন) — Local AI assistant for OPPO F17 / Termux

Sopno is the renamed personal local AI assistant in this repository. It uses Termux, FastAPI, SQLite, llama.cpp, and a GGUF model. The selected model is **Qwen3.5-4B-Uncensored-HauhauCS-Aggressive**, quantized as **Q4_K_M**.

No hosted AI provider, cloud inference API, API key, or cloud fallback is configured. The web app talks only to the llama.cpp process on the phone through 127.0.0.1. That local connection is not a third-party AI service. After setup, chat inference can work without internet.

## Device target and model choice

- Device: OPPO F17, 6 GB RAM / 128 GB storage
- Chipset: Qualcomm Snapdragon 662, 8 CPU cores, Adreno 610
- Android environment: Termux on Android 12
- Runtime: latest llama.cpp source, CPU-only by default
- Model: Qwen3.5-4B-Uncensored-HauhauCS-Aggressive
- Quantization: Q4_K_M (about 2.71 GB)
- Context: 1,536 tokens by default to reduce memory pressure
- KV cache: Q8_0
- CPU threads: 4 by default; benchmark 2, 4, 6, and 8 on the actual phone

This 4B Q4_K_M model is a practical upper-size choice for this 6 GB phone while retaining more quantized model quality than a smaller 1.5B model. It is not guaranteed to fit under every Android memory condition: Android, runtime buffers, KV cache, and other apps also use RAM. If loading fails or Android kills Termux, close other apps and inspect the llama.cpp log. Do not assume the advertised 262K context is usable on this phone; the configured context is intentionally much smaller. Long-context/thinking behavior may therefore be limited.

The model card describes this as a strongly uncensored Qwen3.5-4B fine-tune. “Uncensored” describes the model's tuning, not a guarantee of factual accuracy or safe judgment. Sopno's application-level boundaries remain in place for unauthorized or harmful actions.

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
2. Clones or updates the latest official llama.cpp source.
3. Builds llama.cpp in Release mode with ARM KleidiAI CPU kernels enabled.
4. Builds `llama-server` and `llama-bench`.
5. Downloads the Q4_K_M model file from the official Hugging Face model repository.

The model download is about 2.71 GB and the source build needs additional temporary storage. Use Wi-Fi, keep Termux open, and ensure several GB of free storage before starting.

Start Sopno:

```bash
bash start.sh
```

Open http://127.0.0.1:8000 in the phone browser. To stop the model runtime, run `bash stop-model.sh` from another Termux session. Stop the FastAPI UI/backend with Ctrl+C in the session running `bash start.sh`.

## Model and runtime sources

- Model card and GGUF files: https://huggingface.co/HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive
- Runtime: https://github.com/ggml-org/llama.cpp
- Quantization: Q4_K_M
- Model card license: Apache-2.0
- No inference provider is required or used.

## Low-memory and speed tuning

The default server settings are deliberately conservative for a 6 GB phone:

- 1,536-token context to limit memory use.
- Q8_0 key/value cache.
- Batch size 64 and micro-batch 32.
- Four generation threads as a starting point; more threads are not automatically faster.
- One parallel slot so multiple requests do not multiply memory use.
- CPU inference only. Adreno 610 GPU offload is not enabled by default.
- Default memory mapping remains enabled; the process does not lock all model pages in RAM.

Benchmark the phone rather than guessing:

```bash
bash benchmark.sh
```

Compare generation throughput (`tg`) for 2, 4, 6, and 8 threads. Run while the phone is cool, close other apps, and repeat if it becomes hot. If the phone runs out of memory:
1. Close other apps and restart Termux.
2. Keep the context at 1,536 or lower.
3. Keep one server slot.
4. Inspect `$HOME/.sopno-llama.log` for the actual load error.
5. Do not enable `--mlock`; it can worsen memory pressure.

## Configuration

`.env` contains only local settings:
- `DARK_DB_PATH`: SQLite database path.
- `LOCAL_LLM_URL`: loopback address of llama.cpp (default `http://127.0.0.1:8081/v1`).
- `LOCAL_LLM_MODEL`: local model alias (default `sopno-local`).

There are no cloud API key variables. The local HTTP connection is bound to 127.0.0.1 and is not exposed to the network.

## Included

- Sopno (স্বপ্ন) assistant name and English + Bangla personality
- Local web UI served only on 127.0.0.1
- Local GGUF inference through llama.cpp
- SQLite chat history
- User-approved saved notes
- Authorized Wireless ADB App Manager

This is a local assistant starter, not a finished autonomous agent or native APK. Persistent notes are user-approved memory; automatic internet research and autonomous model-weight training are not yet implemented. It does not silently control Android, access SIM data, execute arbitrary shell commands, make payments, or operate other apps.

## Android App Manager

First connect the phone to itself through Android 12 Wireless debugging from Termux:

```bash
adb pair PHONE_IP:PAIRING_PORT
adb connect PHONE_IP:CONNECTION_PORT
adb devices
```

The connection must show one device with state `device`. Then use Android App Manager in the local Sopno web UI.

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
