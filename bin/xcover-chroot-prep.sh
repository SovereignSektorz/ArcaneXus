#!/usr/bin/env bash
# Executed inside proot rootfs as root-in-proot (unprivileged on Android)
set -euo pipefail

# Guard against accidental execution on Termux host
if [ -n "${TERMUX_VERSION:-}" ] || [ "${PREFIX:-}" = "/data/data/com.termux/files/usr" ]; then
  echo "ERROR: Refusing to run guest prep script directly on Termux host." >&2
  exit 1
fi

D="${1:-unknown}"
export DEBIAN_FRONTEND=noninteractive
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# Only write /etc/resolv.conf if it is writable and not a read-only bind mount
if [ -w /etc/resolv.conf ] && ! grep -q 'nameserver' /etc/resolv.conf 2>/dev/null; then
  printf 'nameserver 1.1.1.1\nnameserver 9.9.9.9\n' > /etc/resolv.conf || true
fi

if [ "$D" = "kali" ]; then
  printf 'deb http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware\n' > /etc/apt/sources.list
fi

apt-get update -y
apt-get install -y --no-install-recommends \
  ca-certificates curl wget git jq ripgrep file unzip tar \
  python3 python3-pip python3-venv \
  dnsutils whois netcat-openbsd nmap whatweb \
  gobuster ffuf sqlmap nikto \
  openssh-client rsync tree less nano procps

mkdir -p /root/ws /root/findings
[ -d /root/shared ] && ln -sfn /root/shared /root/storage

cat > /etc/profile.d/xcover.sh <<'EOS'
export PATH="/root/ws/bin:$PATH"
export XC=1
alias ll='ls -lah'
alias ws='cd /root/ws'
EOS
chmod 0644 /etc/profile.d/xcover.sh

cat > /root/README.xcover <<'EOS'
Non-root proot. TCP connect scans only. Workspace = /root/ws (host: staging/chroot).
Findings go to /root/findings. No monitor mode, no ARP spoofing, no systemd.
EOS

apt-get clean
echo "prep complete for $D"
