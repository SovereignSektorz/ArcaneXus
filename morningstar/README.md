# MorningStar // Lucifer Embodied — XCover Termux

Direct installation on Samsung Galaxy XCover Pro (Android 13 / Termux), with a portable installer for other Termux devices.

## Install
From the extracted folder in Termux:
```bash
bash install.sh
```
Then reload:
```bash
source ~/.bashrc
```

## Commands
- `morningstar` / `morningstar status` — status header and link/threat/dawn readouts
- `whoami` — Michael Sandford / SurDemise / Lucifer embodied
- `sigil`, `dawn`, `banter`, `threat [quiet|stirring|burning|infernal]`
- `rain [--seconds 3]`, `uptime`, `about`
- `confess <text>` and `confessions` — append-only local JSONL journal under ~/.local/state/morningstar/

## Sunrise
Run `morningstar dawn --locate` once to request the phone's location through Termux:API and save coordinates locally. Alternatively use `morningstar location LATITUDE LONGITUDE`. The next sunrise is calculated using the device timezone. Without coordinates it says so; it does not guess a location.

## Safety
Threat level is an operator-set display, not threat detection. The interface does not grant authority, root access, or autonomous execution. Confessions stay on-device; they are not browser localStorage.
