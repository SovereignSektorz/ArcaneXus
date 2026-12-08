# ArcaneXus XCover — Offline Terminal Guide

## Local-first operating model

The XCover is configured as a rootless Termux operator terminal. The local shell, Python runtime, SSH client/server, Git, tmux, llama.cpp, ArcaneXus runtime, and local GGUF models do not require an internet connection for their local functions.

The Dell terminal is an SSH session to the separate Dell computer. It works over a reachable local network or VPN; it cannot operate while the Dell is powered off or while no route exists. No cloud service is required for a direct LAN SSH session.

## Daily commands

| Command | Function |
|---|---|
| `ax` | ArcaneXus dashboard |
| `axstart` | Start XCover SSH services, enter workspace, open dashboard |
| `ax status` | Runtime and safety state |
| `ax doctor` | Run all local regression suites and model checksum checks |
| `axcheck` | Offline readiness report, including Dell reachability |
| `axroot` / `xcover` | Enter the ArcaneXus workspace |
| `ms` | Start persistent MorningStar chat |
| `msstatus` | MorningStar and model status |
| `msask TEXT` | One-shot MorningStar prompt |
| `mscouncil TEXT` | One model, six reasoning lenses |
| `mgen` | Interactive general GGUF model |
| `mcode` | Interactive coding GGUF model |
| `mexp` | Interactive experimental GGUF model |
| `mgenask TEXT` / `mcodeask TEXT` / `mexpask TEXT` | One-shot model prompts |
| `mverify` | Verify local model inventory and SHA-256 checksums |
| `dell` | Open the configured Dell SSH terminal |
| `dellstatus` | Read-only Dell DNS, SSH, and authentication test |
| `dellsetup` | Configure Dell host and username after verifying its LAN address |
| `dellkey` | Display the existing XCover public key for Dell installation |
| `sshon` / `sshoff` / `sshstatus` | Start, stop, or inspect the XCover's inbound SSH services |

## Model selection

- General: Qwen3 0.6B Q4_K_M.
- Coding: Qwen2.5-Coder 0.5B Instruct Q4_K_M.
- Experimental: Qwen3 0.6B derivative Q3_K_M.

All three local models were loaded and prompt-tested on the XCover. MorningStar's loopback-only API path was also tested and returned `READY`. Models are loaded on demand. Do not start multiple model servers at once on the XCover. Exit a model session when finished to release memory.

## Verification

The corrected `ax doctor` discovers the tests in their actual test directories. Latest run: **199 tests passed**, across MorningStar, Mind/Loom, Runtime/Familiar, Operations/Policy, Ledger, OneStack, Mobile Throne, Remaining Subsystems, Symbiotic Fabric, and XCover tooling. All three model SHA-256 checksums passed.

## SSH / Dell

The configured SSH alias is `dell`, using the existing Ed25519 identity at `~/.ssh/arcanexus_xcover_ed25519`. The current target name is `VoidSpace`; its DNS resolution and the Dell's availability have not been verified because the Dell Remote Desktop Commander agent was offline during the last audit.

Run `dellstatus` when both devices are on the same trusted LAN/VPN. Do not accept a changed SSH host key without verifying the Dell's host-key fingerprint through a trusted local channel. Do not replace the host address with an old DHCP address.

## Offline boundaries

- Local shell, files, tests, models, and local reasoning: available offline.
- Dell terminal: requires the Dell powered on and reachable over LAN/VPN.
- GitHub, package downloads, cloud synchronization, and external websites: require internet.
- Android may suspend Termux in the background; disable battery optimization for Termux and use `termux-wake-lock` only when sustained foreground work is needed.
- The boot hook at `~/.termux/boot/00-arcanexus-services` is present and executable. The separate Termux:Boot Android app was not detected, so automatic service startup after reboot is not verified. Use `axstart` after opening Termux; install Termux:Boot when internet is available if you want boot-triggered startup.

## Safety state

Authority remains UNVERIFIED. Policy remains REVIEW. Write gate remains LOCKED_REVIEW_REQUIRED. Execution remains DISABLED. Local model output is proposal data, not authorization or physical evidence.
