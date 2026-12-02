# MorningStar XCover Deployment

Date: 2026-12-02
Device: Samsung Galaxy XCover Pro / Android 13 / Termux
State: DIRECT_TERMUX_INSTALL_VERIFIED

## Installed directly on the Galaxy
- MorningStar interactive shell prompt and boot motif.
- Direct shell commands: whoami, sigil, dawn, banter, threat, rain, uptime, about, confess.
- Bash command completion for MorningStar subcommands; native history and Ctrl+L retained.
- Local command implementation: ~/.local/share/morningstar/morningstar.py
- Shell integration: ~/.local/share/morningstar/init.sh
- Confession journal: ~/.local/state/morningstar/confessions.jsonl (append-only JSONL, mode 0600).

## Status semantics
- Threat level is operator-set display state, not a threat detection engine.
- Link readout checks local Ollama port 11434 and the wg-matrix0 interface.
- Sunrise uses a local solar calculation and the phone timezone. Set it once with dawn --locate (Termux location permission) or morningstar location LAT LON.
- Kernel 6.6.6-lightbringer and /dev/dawn are boot-screen motifs; Android's real kernel and mount table are unchanged.
- No root, authority grant, arbitrary command execution, or hardware actuation is enabled.

## Portable Termux installer
Downloads:
- MorningStar-XCover-Termux-1.0.0.zip
- install-morningstar.sh

On another Termux device, place both files in Downloads and run:
`bash ~/storage/downloads/install-morningstar.sh`

Installer ZIP SHA-256:
`3efbe923a30da10dab445ceaecd3a59452ca5463a043a6d219d4bd63eaa07000`

## Android APK
- App label: MorningStar
- Version: 3.0-MORNINGSTAR
- Package ID: com.arcanexus.devadmin
- Debug-signed APK staged at Downloads/MorningStar-3.0-debug.apk.
- SHA-256: `bcb0970fd4a590d85a8226a1119d387e9926244152270c6f7295f1cec5b8cea9`
- APK signature verified. It is not installed; the currently installed app package is com.arcanexus.personal, so this APK is a separate app and was not forced over it.

## Verification
- 14/14 convergence suites passed.
- 173 unit tests passed.
- MorningStar CLI tests: 4/4 passed.
- MorningStar seed checksum and fail-closed contract: passed.
- Ledger chain verification: passed; no ledger records appended.
- Portable installer manifest and ZIP checksums: passed.
- Gradle :app:assembleDebug: BUILD SUCCESSFUL.
- Sunrise algorithm smoke test: passed using sample coordinates only; no user location was queried or stored.

Detailed convergence log:
`logs/convergence_20261202T160333Z.log`

Convergence report:
`99_Reports/XCOVER_CONVERGENCE_20261202T160333Z.md`
