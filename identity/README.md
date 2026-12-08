# ArcaneXus portable identity

The profile identifies Michael Sandford / SurDemise (SOV-MS-001) and the user-authored symbolic archetype metadata. The archetype is descriptive only and grants no operating-system or application privileges.

The target environment is ArcaneXus Linux Edge, with a Debian 13 Trixie Linux userspace. On the XCover Pro, Debian currently runs under PRoot-Distro on the device's existing Android 13 kernel; this is not a native kernel replacement or Android removal.

## Encrypted MorningStar state

Install the profile and CLI with install.sh. The CLI supports:

- anx-identity status — show the local identity.
- anx-identity backup — create a timestamped age-encrypted state archive and upload it to the configured rclone remote.
- anx-identity login — download the newest archive, decrypt it, verify the canonical identity, and offer an additive restore.

The default remote is gdrive:ArcaneXus_Sovereign_Sync/identity. Set ANX_IDENTITY_REMOTE to override it. The snapshot includes MorningStar_Drive, the SQLite chat history using SQLite's backup API, and the small ArcaneXus vault state directories. It excludes private keys, certificates, OAuth configuration, environment files, sockets, WAL sidecars, caches, Git metadata, and symlinks.

Each backup requires a passphrase entered directly into age in the local terminal. The passphrase and plaintext archive are not retained. Restore requires typing RESTORE; it merges files without deleting remote or local content and creates a pre-restore snapshot before overwriting existing data. Use the same passphrase on each system. Each system must separately have age, rclone, and an authorized rclone remote.

This is encrypted, user-invoked state portability—not a central identity server or automatic background synchronization. Remote authentication and continuous synchronization remain unconfigured until a first encrypted backup is uploaded and verified. Never place OAuth tokens, private keys, or recovery secrets in this profile or in a release ISO.

MorningStar remains a cognitive/governance layer. ArcaneXus policy is the authority boundary; model output cannot authorize itself. Default mode is read-only, and screen automation is disabled by default.
