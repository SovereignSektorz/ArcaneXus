# MorningStar Universal AI Interface

Status: BUILT — debug APK compiled successfully; local llama.cpp HTTP smoke test passed. Android UI installation and provider-by-provider integration tests remain pending.

## Purpose
One provider-neutral chat workspace inside the ArcaneXus Android app. The interface does not clone proprietary provider applications; it unifies their supported model APIs behind one conversation UI.

## Providers
- Local: llama.cpp OpenAI-compatible endpoint; Ollama native chat endpoint.
- Cloud native: OpenAI-compatible chat completions, Anthropic Messages, Google Gemini generateContent.
- Aggregators and compatible services: OpenRouter, Groq, DeepSeek, Mistral, xAI, Perplexity, and custom OpenAI-compatible endpoints.

Model names and endpoints are editable per provider. Endpoint/model profiles persist locally. Credentials are masked in the UI and are encrypted with an Android Keystore AES-GCM key when the operator chooses to save them.

## Runtime behavior
- Requests run on an IO coroutine, not the UI thread.
- Responses use one normalized role/content message format.
- Provider errors are surfaced in the workspace and written to the local diagnostic audit without recording credentials or prompt bodies.
- Cleartext traffic is denied by default; exceptions are limited to the configured loopback and WireGuard host endpoints.
- AI output remains advisory. It cannot authorize system operations or obtain shell/device privileges.

## Known limits
- This milestone implements non-streaming text chat only.
- Image, audio, video, tool calling, file upload, provider discovery, automatic model catalog refresh, multi-provider parallel comparison, and persistent conversation history are not implemented.
- Cloud provider credentials and account entitlements must be supplied by the operator.
- Local llama.cpp endpoint was detected on 127.0.0.1:8080 at implementation time and is the default selected provider; Ollama on 11434 and the prior 1131 endpoint were not listening during that check.

## Verification
- Android debug build completed successfully after provider expansion and persisted profiles.
- Local llama.cpp endpoint on 127.0.0.1:8080 returned the expected test response through /v1/chat/completions.
- Debug APK copied to /sdcard/Download/ArcaneXus-AI-Hub-debug.apk.
- APK SHA-256: f8cbe5556a62973c757ca48ff9d8afb6808598d4501f36a6f7d738d5ef0a7bba.
- Installation/update is not yet verified; direct package-manager installation from Termux was denied by Android file-context restrictions. Operator confirmation through the Android package installer remains required.
