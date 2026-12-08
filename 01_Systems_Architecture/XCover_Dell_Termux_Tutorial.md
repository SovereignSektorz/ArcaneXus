# ArcaneXus XCover to Dell Full Setup Tutorial

**Purpose:** Use the Samsung XCover Pro as a rootless Termux command console for the Dell XPS 8700 running Debian. The Dell is the compute and deployment target. The phone is the portable controller.

## 0. Current safety state

The XCover control plane is local and operational. MorningStar's MS-002 null-adapter tests cover its review workflow. Execution remains disabled until the authoritative architecture and capability controls are recovered and validated. SSH login is transport access, not ArcaneXus authorization.

## 1. XCover Termux baseline

Open Termux and run:

~~~bash
ax status
ax diagnose
ax tutorial
~~~

Open the interactive menu:

~~~bash
ax
# or
ax menu
~~~

The menu provides status, diagnostics, verification, Dell pairing, key handling, connection, tutorial, and ledger access.

## 2. Prepare Debian on the Dell

On the Dell itself, open a terminal. Update packages and install remote-management tools:

~~~bash
sudo apt update
sudo apt install -y openssh-server tmux git curl python3 python3-venv python3-pip rsync
sudo systemctl enable --now ssh
systemctl status ssh --no-pager
~~~

If Debian uses a firewall, allow SSH only on the trusted LAN. Do not expose port 22 directly to the public internet.

Find the Dell's current LAN address and Linux username:

~~~bash
hostname -I
whoami
~~~

Record the current address. DHCP addresses can change, so use a DHCP reservation on the router if available.

## 3. Configure the XCover SSH target

On the XCover in Termux:

~~~bash
ax dell setup
~~~

Enter the Dell's current IP address and Linux username. This creates the dell SSH alias in ~/.ssh/config.

Create a dedicated key:

~~~bash
ax dell keygen
~~~

Choose a passphrase if practical. Display the public key:

~~~bash
ax dell copy-key
~~~

Copy the complete ssh-ed25519 public-key line. On the Dell, add it to the target user's ~/.ssh/authorized_keys:

~~~bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
nano ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
~~~

Paste the public key as one complete line and save.

## 4. Test the connection

On XCover:

~~~bash
ssh dell
~~~

Or use:

~~~bash
ax dell connect
~~~

The first connection asks you to verify the Dell host key. Compare the fingerprint shown by SSH with the fingerprint on the Dell before accepting it.

## 5. Persistent interactive work with tmux

After connecting to the Dell:

~~~bash
tmux new -As arcanexus
~~~

This creates or reconnects to the persistent arcanexus terminal session. Detach without stopping work using CTRL+B, then D. Reconnect later with:

~~~bash
ssh dell
tmux attach -t arcanexus
~~~

List sessions:

~~~bash
tmux ls
~~~

## 6. Establish the ArcaneXus workspace on Dell

Do not overwrite an existing checkout or release. First inspect:

~~~bash
ls -la ~/ArcaneXus ~/arcanexus_ios ~/arcanexus_termux 2>/dev/null
find ~/ArcaneXus -maxdepth 3 -type f 2>/dev/null | head -200
~~~

Recover the authoritative UNIFIED_REALITY_SPEC.md, source repository, and release provenance before promoting code. Intended roles:
- ~/ArcaneXus: specifications and documentation.
- ~/arcanexus_ios: authoritative runtime and integration spine.
- ~/arcanexus_termux: staging and build workspace.

## 7. Baseline Debian diagnostics

On Dell:

~~~bash
printf '\n=== OS ===\n'; cat /etc/os-release
printf '\n=== KERNEL ===\n'; uname -a
printf '\n=== CPU ===\n'; lscpu | head -30
printf '\n=== MEMORY ===\n'; free -h
printf '\n=== STORAGE ===\n'; df -h
printf '\n=== SERVICES ===\n'; systemctl --failed
printf '\n=== LISTENERS ===\n'; ss -lntup
~~~

Capture the output before changing services or deploying code.

## 8. XCover diagnostics and recovery

On XCover:

~~~bash
ax status
ax diagnose
ax verify
ax ledger
~~~

ax verify may report REVIEW_REQUIRED while the master spec is absent. That is expected and must not be bypassed.

## 9. Termux keyboard controls

The XCover configuration enables Samsung's character-input workaround and a simple two-row extra-key layout. After settings reload, fully close and reopen Termux if the app does not refresh the key row.

- Top row: ESC, TAB, CTRL, ALT, HOME, UP, END.
- Bottom row: slash, minus, LEFT, DOWN, RIGHT, PGUP, PGDN.
- Android Back remains the normal back action.
- Terminal bell is ignored to prevent vibration/beep feedback from being mistaken for missed taps.

If physical touchscreen taps still register incorrectly outside Termux, check Android touch/accessibility settings and screen protector condition. A terminal config cannot repair a hardware digitizer fault.

## 10. Operating sequence

Each work session:

~~~bash
ax
~~~

Choose diagnostics, then Dell connect. On Dell:

~~~bash
tmux new -As arcanexus
~~~

Before deployment:
1. Recover and hash the master specification and source.
2. Confirm repository and release provenance.
3. Run tests in staging.
4. Review every proposed file and service change.
5. Deploy only after validation and explicit authorization.
6. Verify runtime behavior and record the result.

## Architecture invariants

- AI output is a proposal, never authorization.
- Simulation success is not physical truth.
- Model output is not sensor observation.
- SSH access is transport access, not authority.
- The XCover remains rootless.
- No production promotion occurs from an unverified staging tree.
