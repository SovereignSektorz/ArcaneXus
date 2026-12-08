# ArcaneXus IPv6 Defensive Lab

**Scope:** the local XCover/Termux device only. This package sends no packets, performs no discovery scans, and does not attempt exploitation or firewall bypass.

## Commands

```sh
cd "$HOME/ArcaneXus/02_Development_Environments/ipv6_defense_lab"
python ipv6_lab.py self-test
python ipv6_lab.py audit
```

- `self-test`: offline tests for IPv6 base headers, Destination Options, Fragment headers, and truncated captures.
- `audit`: records local kernel/platform, readable IPv6 and conntrack sysctls, installed Debian package versions when available, and listening sockets visible in `/proc/net`.
- `parse-hex HEX`: parses a supplied packet capture represented as hex; it does not open a socket.

## Evidence

- `findings.sqlite3`: append-only audit snapshots.
- `latest_audit.json`: latest machine-readable audit.

## Interpretation limits

This is an inventory, not a CVE verdict. Kernel release strings and package names alone cannot establish vulnerability status where vendor backports exist. Compare the exact device kernel build against the relevant vendor advisory and patch source before assigning a status. Missing sysctls or package metadata mean **unknown**, not safe.
