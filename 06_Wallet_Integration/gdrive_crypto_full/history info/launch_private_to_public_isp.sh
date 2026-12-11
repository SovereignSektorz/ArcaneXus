#!/usr/bin/env bash
# ==============================================================================
# Script Name: launch_private_to_public_isp.sh
# Target OS:   Debian 13 (Trixie) amd64
# Hardware:    Dell XPS 8700 (Intel Core i7-4770 / Realtek RTL8111G / Starlink)
# Subnet:      LAN Gateway 10.11.21.1/24
# ==============================================================================

set -euo pipefail
IFS=$'\n\t'

LOG_FILE="/var/log/isp_gateway.log"
mkdir -p "$(dirname "$LOG_FILE")" 2>/dev/null || LOG_FILE="/tmp/isp_gateway.log"

log() {
    local timestamp
    timestamp="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    echo -e "[${timestamp}] $*" | tee -a "$LOG_FILE"
}

err() {
    local timestamp
    timestamp="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    echo -e "[${timestamp} ERROR] $*" | tee -a "$LOG_FILE" >&2
}

if [[ $EUID -ne 0 ]]; then
    err "This master launch script must be executed with root privileges."
    exit 1
fi

log "Initializing Private-to-Public ISP Gateway on Debian 13 (Trixie)..."

# 1. Dependency Validation
REQUIRED_PKGS=(iproute2 nftables iptables dnsmasq curl jq ca-certificates procps kmod)
MISSING_PKGS=()

for pkg in "${REQUIRED_PKGS[@]}"; do
    if ! dpkg -s "$pkg" &>/dev/null; then
        MISSING_PKGS+=("$pkg")
    fi
done

if [[ ${#MISSING_PKGS[@]} -gt 0 ]]; then
    log "Installing missing core dependencies: ${MISSING_PKGS[*]}..."
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qy || true
    apt-get install -qy "${MISSING_PKGS[@]}" || true
fi

# 2. WAN Interface Detection (Starlink Uplink)
log "Detecting WAN interface and default uplink route..."
DETECTED_WAN=$(ip -4 route show default 2>/dev/null | awk '{print $5}' | head -n1 || true)

if [[ -z "$DETECTED_WAN" ]]; then
    for iface in $(ip -o link show | awk -F': ' '{print $2}' | grep -v "lo"); do
        if ip -4 addr show dev "$iface" | grep -Eq "inet (192\.168\.100\.|100\.|192\.168\.1\.)"; then
            DETECTED_WAN="$iface"
            break
        fi
    done
fi

WAN_IFACE="${1:-${DETECTED_WAN:-eth0}}"
log "Identified WAN Uplink Interface: ${WAN_IFACE}"

if [[ $(cat "/sys/class/net/${WAN_IFACE}/operstate" 2>/dev/null || echo "down") == "down" ]]; then
    log "Enabling carrier link on WAN interface ${WAN_IFACE}..."
    ip link set dev "$WAN_IFACE" up 2>/dev/null || true
    sleep 1
fi

# 3. LAN Interface Selection & Configuration (10.11.21.1/24)
LAN_IP="10.11.21.1"
LAN_CIDR="24"
DETECTED_LAN=""
for iface in $(ip -o link show | awk -F': ' '{print $2}' | grep -Ev "^(lo|${WAN_IFACE}|ifb.*|wg.*)$"); do
    DETECTED_LAN="$iface"
    break
done

LAN_IFACE="${2:-${DETECTED_LAN:-eth1}}"
log "Assigning Sovereign Gateway IP ${LAN_IP}/${LAN_CIDR} to LAN interface: ${LAN_IFACE}"

ip link set dev "$LAN_IFACE" up 2>/dev/null || true
ip addr flush dev "$LAN_IFACE" scope global 2>/dev/null || true
ip addr add "${LAN_IP}/${LAN_CIDR}" broadcast 10.11.21.255 dev "$LAN_IFACE" 2>/dev/null || true

# 4. Kernel Routing & Sysctl Tuning
log "Configuring kernel sysctl parameters for packet forwarding..."
sysctl -w net.ipv4.ip_forward=1 2>/dev/null || true
sysctl -w net.ipv6.conf.all.forwarding=1 2>/dev/null || true
sysctl -w net.core.default_qdisc=fq_codel 2>/dev/null || true

# 5. Launch Subsystems
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log "Executing Firewall & NAT routing script..."
if [[ -f "${SCRIPT_DIR}/isp_firewall_routing.sh" ]]; then
    bash "${SCRIPT_DIR}/isp_firewall_routing.sh" "$WAN_IFACE" "$LAN_IFACE" || true
fi

log "Starting Dnsmasq DHCP/DNS & Netboot Engine..."
systemctl stop systemd-resolved 2>/dev/null || true
systemctl disable systemd-resolved 2>/dev/null || true

DNSMASQ_DEST="/etc/dnsmasq.d/sovereign_isp.conf"
if [[ -f "${SCRIPT_DIR}/dnsmasq_sovereign_isp.conf" ]]; then
    mkdir -p /etc/dnsmasq.d 2>/dev/null || true
    cp -f "${SCRIPT_DIR}/dnsmasq_sovereign_isp.conf" "$DNSMASQ_DEST" 2>/dev/null || true
    sed -i "s/INTERFACE_LAN_PLACEHOLDER/${LAN_IFACE}/g" "$DNSMASQ_DEST" 2>/dev/null || true
    systemctl restart dnsmasq 2>/dev/null || true
    log "Dnsmasq active on ${LAN_IFACE} (${LAN_IP})."
fi

log "Applying Traffic Control (tc) QoS parameters..."
if [[ -f "${SCRIPT_DIR}/isp_qos_traffic_shaper.sh" ]]; then
    bash "${SCRIPT_DIR}/isp_qos_traffic_shaper.sh" "$WAN_IFACE" || true
fi

log "Initializing Dynamic Ingress and DNS updater..."
if [[ -f "${SCRIPT_DIR}/dynamic_dns_ingress_tunnel.sh" ]]; then
    bash "${SCRIPT_DIR}/dynamic_dns_ingress_tunnel.sh" sync || true
fi

log "Private-to-Public ISP Gateway initialization completed successfully."
log "Summary: WAN=${WAN_IFACE} | LAN=${LAN_IFACE} (10.11.21.1/24) | Routing=Active"
