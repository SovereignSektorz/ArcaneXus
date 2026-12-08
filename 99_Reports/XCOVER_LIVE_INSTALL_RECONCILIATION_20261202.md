# XCover Live Installation Reconciliation

Date: 2026-12-02
Target: Samsung Galaxy XCover Pro SM-G715U1 / Android 13 / ARM64 / Termux
Method: Live inspection through the connected Termux Desktop Commander agent

## Verified present

- Termux Desktop Commander device is online and accessible.
- ArcaneXus workspace exists at $HOME/ArcaneXus with Git metadata and the expected architecture directories.
- Node.js v24.22.3, Python 3.14.10, Git 2.56.1.
- Native Termux account confirmed as u0_a322.
- OpenSSH daemon process is running; configured SSH port is 8022.
- ArcaneXus CLI is present; `ax status` reports the master spec and runtime present.
- MorningStar CLI is installed and responds to `morningstar status`.
- MorningStar seed manifest checksums and fail-closed contract pass.
- MorningStar runtime reports LOCAL_INFERENCE_READY; its Qwen3-0.6B GGUF model file is present.
- Ollama service responds on 127.0.0.1:11434 and lists morningstar:latest.
- Existing Android packages include com.arcanexus.personal, Termux, Termux:API, Termux:Widget, Termux:Tasker and Termux:Styling.
- Android debug APK exists and is staged in shared Downloads as MorningStar-3.0-debug.apk.
- Termux boot scripts and ArcaneXus shortcuts are present.
- Fresh convergence run: 14 suites passed, 0 failed. See logs/convergence_20261202T194040Z.log.
- Ledger chain verification passed without appending records.

## Runtime and governance state

- Authority: UNVERIFIED.
- Policy: REVIEW.
- Write gate: LOCKED_REVIEW_REQUIRED.
- Execution: DISABLED.
- This is intentional fail-closed behavior; no authority or execution permission was granted by this audit.

## Not yet live-verified / pending

- ArcaneXus core daemon on port 1121 is not running.
- Dell staging/router service on port 1124 is not running.
- Local llama.cpp server on port 1131 is not running.
- Ollama model is installed/listed but /api/ps reports no model currently loaded; inference was not forced during this audit.
- Available memory observed: approximately 648 MB. The existing edge configuration requires 850 MB available before loading its model, so the llama.cpp server was not started.
- WireGuard interface state and network interfaces could not be enumerated because Android denied netlink access to the Termux process.
- Dell peer connectivity and SSH authentication have not been verified.
- The MorningStar debug APK is staged, not installed. The installed ArcaneXus app package remains com.arcanexus.personal.
- Boot scripts exist, but their full boot-time execution and Android battery/background behavior have not been tested.
- External Drive sync was not run; the existing sync helper can copy data to Drive and was deliberately not triggered.
- Git worktree contains staged and unstaged additions. No commit, reset, checkout, clean, or destructive sync was performed.

## Conclusion

The XCover has a substantial, working rootless ArcaneXus/MorningStar software installation and passes the current 14-suite regression gate. It is not accurate to call every subsystem fully operational: network mesh/Dell pairing, the core/router daemons, live local inference under the memory guard, and the optional APK installation remain pending. Preserve the current worktree and retain the fail-closed authority state until separately verified and authorized.
