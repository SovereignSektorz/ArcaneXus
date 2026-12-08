# MorningStar Local Inference Adapter

**Status:** IMPLEMENTED CANDIDATE — local smoke test required after installation  
**Backend:** Termux llama.cpp llama-server, loopback only  
**Default model:** Qwen3 0.6B; memory-aware fallback to Qwen2.5-Coder 0.5B  
**Persistence:** local JSONL conversation memory under 07_Mind/conversations/

## Commands

- ax morningstar status
- ax morningstar roles
- ax morningstar ask "question"
- ax morningstar chat
- ax morningstar council "question"
- ax morningstar memory

The chat command starts one local model server for the duration of the session, binds it to 127.0.0.1 on an ephemeral port, uses the existing local API key file, and stops the server on exit. One model is loaded at a time. Context is limited to 512 tokens and inference is on-demand.

The six council roles are reasoning lenses. The council command asks one model to apply all six lenses; it does not launch six independent models or constitute consensus.

Conversation records are stored locally in JSONL. /new archives the current conversation and begins a clean one. No cloud sync is performed by this adapter.

## Authority boundary

This adapter provides text inference only. It has no shell, filesystem-write, network-tool, connector, device-control, ledger-write, or actuator interface. It cannot authorize actions. Model output remains untrusted proposal data. The MS-002 seed and its explicit proposal-only approval workflow remain separate and unchanged. This adapter does not establish consciousness or subjective experience.
