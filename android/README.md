# SOPNO AI — Native Android app

This folder contains the native Kotlin + Jetpack Compose Android client for the existing Termux/FastAPI local assistant.

## Target
- Android 12+ (minSdk 31)
- Kotlin 2.0.21, Android Gradle Plugin 8.7.3
- Jetpack Compose Material 3
- Local SQLite storage for chat history, notes and tasks
- FastAPI connection to the existing local model backend

## Build
Open the android/ folder in Android Studio (JDK 17), allow Gradle sync, then choose Build > Build Bundle(s) / APK(s) > Build APK(s).

The debug APK is generated at: android/app/build/outputs/apk/debug/app-debug.apk

A GitHub Actions workflow also builds the debug APK and publishes it as a downloadable workflow artifact.

## Connect to the existing Termux backend
1. Start the existing backend and local model in Termux using the repository setup instructions.
2. Open SOPNO > Settings.
3. Set the backend URL to http://127.0.0.1:8000.
4. Open Chat and send a message.

The app expects POST /api/chat with JSON {"message":"..."} and a JSON response containing {"reply":"..."}.

## Current features
- Chat screen connected to the local FastAPI endpoint
- Speech recognition intent for voice input
- Text-to-speech replies for recognized voice messages
- Skills enable/disable preferences
- Persistent local notes with delete
- Persistent local tasks with completion and delete
- Backend URL settings
- Owner-approval principles documented in the self-improvement screen

## Important limitations
This is an initial native client implementation. Voice recognition depends on an installed Android speech-recognition provider. The app does not currently implement background wake-word listening, remote device control, web search execution, task notifications, or source-code patch application. Those require separate permissioned modules and testing.

Self-improvement must operate on a user-selected source workspace, create backups, show diffs and require approval. Android does not permit an ordinary app to rewrite its installed executable APK in place; changed code must be rebuilt and installed as an update.
