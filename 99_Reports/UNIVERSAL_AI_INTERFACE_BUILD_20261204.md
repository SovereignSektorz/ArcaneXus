# Universal AI Workspace — Build Receipt
Date: 2026-12-04
Node: XCOVER_PRO_EDGE
Project: /data/data/com.termux/files/home/ArcaneXus

## Result
- Android debug build: BUILD SUCCESSFUL
- Build task: :app:assembleDebug
- Provider adapters: Ollama, llama.cpp/OpenAI-compatible, OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Mistral, xAI, Perplexity, custom OpenAI-compatible
- Credentials: AES-GCM encrypted with Android Keystore when explicitly saved
- Provider endpoint/model profiles: persisted locally
- Cleartext network policy: disabled globally; allowed only for 127.0.0.1, localhost, and 10.11.21.1
- Local llama.cpp health: HTTP 200 at 127.0.0.1:8080/health
- Local inference smoke test: PASS; returned the expected phrase from Qwen3-0.6B GGUF
- APK: /sdcard/Download/ArcaneXus-AI-Hub-debug.apk
- APK size: 8,847,410 bytes
- SHA-256: 7365b6815932ab5b8707015c68d6af2fa9bdae38681a1210caaec2c843f08701

## Not verified
- Android package installation/update; package manager could not read the Termux-private APK path and installer confirmation was not observed.
- End-to-end app UI request for each cloud provider; no provider credentials were supplied.
- Streaming, multimodal inputs, parallel provider comparison, tool calls, persistent conversation transcripts, and model discovery are future work.

## Repository scope
The repository intentionally excludes app/, generated builds, runtime state, and other deployment artifacts. Source changes remain local and were not force-added or committed.


## Follow-up hardening — 2026-12-04
- Conversation history now persists per provider in app-private SharedPreferences; the most recent 80 messages are restored when switching providers or reopening the workspace.
- NEW CHAT clears that provider's saved transcript.
- llama.cpp profile now matches the XCover edge runtime: endpoint `http://127.0.0.1:1131/v1/chat/completions`, model ID `qwen-edge-0.5b`.
- Existing saved llama.cpp profiles using port 8080 or a filesystem path as the model ID are migrated on load.
- Rebuild: `:app:assembleDebug` — BUILD SUCCESSFUL (37 tasks; 5 executed).
- Updated APK: `/sdcard/Download/ArcaneXus-AI-Hub-debug.apk`; size 8,848,783 bytes; SHA-256 `ee2659f6767e39e6db3ae7e8a3fbaa49ecd208a2f9b82d7172bfd2e35fce8e7a`.
- APK metadata verified: package `com.arcanexus.devadmin`, versionCode 3, versionName `3.0-MORNINGSTAR`.
- Installation/update remains pending Android package-installer approval; installed package currently remains a different build.
- Local inference service is stopped. Current available memory is below the edge startup script's 850 MB floor, so model startup was not forced.
- Conversation transcripts are app-private but not separately encrypted. API credentials remain protected by Android Keystore AES-GCM.
- Cloud-provider end-to-end requests remain unverified because no provider credentials were supplied.
- App source remains intentionally excluded by repository `.gitignore`; edits are local and not committed or pushed.
- Signing compatibility checked: updated APK certificate SHA-256 matches the currently installed `com.arcanexus.devadmin` package certificate, so an in-place update is signature-compatible.
- Android installer was opened for the updated APK; package manager still reports the prior installed build, so user confirmation has not yet been observed.
