# DARK AI — Local GGUF edition for OPPO F17 / Termux

DARK AI is a local-only personal assistant for Android using Termux, FastAPI, SQLite, llama.cpp, and a GGUF model. The selected model is **DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic**, downloaded from Hugging Face and run directly on the phone.

**No hosted AI provider, cloud inference API, API key, or cloud fallback is configured.** The web app talks only to the llama.cpp process on the phone through the loopback address `127.0.0.1`. That local connection is not a third-party AI service. After setup, chat inference can work without internet.

## Device target

- Device: OPPO F17, 6 GB RAM / 128 GB storage
- Chipset: Qualcomm Snapdragon 662, 8 CPU cores, Adreno 610
- Android environment: Termux on Android 12
- Runtime: llama.cpp, CPU-only by default
- Quantization: Q4_K_S (2.63 GB model file)
- Context: 1,536 tokens by default
- KV cache: Q8_0
- CPU threads: 4 by default (benchmark 2, 4, 6, and 8 on the actual phone)

The phone's official specifications list Snapdragon 662 and 6 GB RAM for this configuration. A 2.63 GB GGUF file does not mean the process needs only 2.63 GB RAM: runtime buffers, KV cache, Android, and other apps also consume memory. Performance is limited by the phone's CPU and memory bandwidth. Expect slower generation than a modern laptop or desktop, and possible thermal throttling during long sessions.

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
2. Clones or updates the official llama.cpp source.
3. Builds llama.cpp in Release mode with Arm KleidiAI CPU kernels enabled for 64-bit ARM.
4. Builds `llama-server` and `llama-bench`.
5. Finds the Q4_K_S GGUF file in the specified Hugging Face repository.
6. Downloads it to `$HOME/models/dark-ai-model.gguf`.

The Q4_K_S model download is about 2.63 GB. The source build needs additional temporary storage. Use Wi-Fi, keep Termux open, and ensure several GB of free storage before starting.

Start DARK AI:

```bash
bash start.sh
```

Open http://127.0.0.1:8000 in the phone browser. To stop the model runtime, open another Termux session and run `bash stop-model.sh`. Stop the FastAPI UI/backend with Ctrl+C in the session running `bash start.sh`.

## Model and runtime sources

- Model: https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic-GGUF
- Runtime: https://github.com/ggml-org/llama.cpp
- Quantization: Q4_K_S
- Model card license: Apache-2.0
- No inference provider is required or used.

## Low-memory and speed tuning

The default server settings are deliberately conservative for a 6 GB phone:

- 1,536-token context to limit KV-cache and prompt memory.
- Q8_0 key/value cache to reduce cache memory versus F16.
- Batch size 64 and micro-batch 32 to avoid large prompt-processing buffers.
- Four generation threads as a starting point; the Snapdragon 662 has four high-performance and four efficiency cores, but using all eight is not automatically faster.
- One parallel slot so multiple requests do not multiply memory use.
- CPU inference only. The Adreno 610 OpenCL route is experimental and is not enabled by default.
- Default memory mapping remains enabled; the process does not lock all model pages in RAM.

To benchmark the phone rather than guess its best thread count:

```bash
bash benchmark.sh
```

This tests 2, 4, 6, and 8 threads with a short prompt/generation workload. Compare the generation throughput (`tg`) and choose the fastest stable result. Run while the phone is cool, close other apps, and repeat if the phone becomes hot. More threads can increase heat and reduce sustained speed.

If the phone runs out of memory or Android kills Termux:
1. Keep the context at 1,536 or lower.
2. Close other apps before starting the model.
3. Keep only one server slot.
4. If Q4_K_S still fails to load, stop and inspect the llama.cpp log before choosing a smaller quantization from the same repository. Q3_K_S (2.12 GB) and Q2_K (1.96 GB) use less storage and generally reduce memory pressure, with some quality loss.
5. Do not use `--mlock` on this phone; forcing every model page to remain resident can make memory pressure worse.

A smaller context and quantization reduce memory needs; they do not make the Snapdragon 662 as fast as a desktop CPU. The benchmark output is the source of truth for this individual phone.

## Configuration

`.env` contains only local settings:
- `DARK_DB_PATH`: SQLite database path.
- `LOCAL_LLM_URL`: loopback address of the llama.cpp process (default `http://127.0.0.1:8081/v1`).
- `LOCAL_LLM_MODEL`: local model alias (default `dark-local`).

There are no cloud API key variables. The local HTTP connection is bound to `127.0.0.1` and is not exposed to the network.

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
