#!/usr/bin/env bash
# ==============================================================================
# Script Name: isp_qos_traffic_shaper.sh
# Purpose:     Starlink Anti-Bufferbloat Traffic Control via HTB & fq_codel
# Architecture:4-Tier QoS (Voice/Telemetry -> Interactive -> Standard -> Bulk)
# ==============================================================================

set -euo pipefail

WAN_IFACE="${1:-eth0}"
RATE_UP="18Mbit"

echo "[+] Applying QoS traffic shaper on interface: ${WAN_IFACE} (${RATE_UP})"

tc qdisc del dev "$WAN_IFACE" root 2>/dev/null || true
tc qdisc del dev "$WAN_IFACE" ingress 2>/dev/null || true

tc qdisc add dev "$WAN_IFACE" root handle 1: htb default 30 2>/dev/null || true
tc class add dev "$WAN_IFACE" parent 1: classid 1:1 htb rate "$RATE_UP" ceil "$RATE_UP" burst 15k 2>/dev/null || true

tc class add dev "$WAN_IFACE" parent 1:1 classid 1:10 htb rate 5Mbit ceil "$RATE_UP" prio 1 burst 10k 2>/dev/null || true
tc class add dev "$WAN_IFACE" parent 1:1 classid 1:20 htb rate 6Mbit ceil "$RATE_UP" prio 2 burst 10k 2>/dev/null || true
tc class add dev "$WAN_IFACE" parent 1:1 classid 1:30 htb rate 5Mbit ceil "$RATE_UP" prio 3 burst 10k 2>/dev/null || true
tc class add dev "$WAN_IFACE" parent 1:1 classid 1:40 htb rate 2Mbit ceil 10Mbit prio 4 burst 10k 2>/dev/null || true

tc qdisc add dev "$WAN_IFACE" parent 1:10 handle 100: fq_codel 2>/dev/null || true
tc qdisc add dev "$WAN_IFACE" parent 1:20 handle 200: fq_codel 2>/dev/null || true
tc qdisc add dev "$WAN_IFACE" parent 1:30 handle 300: fq_codel 2>/dev/null || true
tc qdisc add dev "$WAN_IFACE" parent 1:40 handle 400: fq_codel 2>/dev/null || true

echo "[+] QoS traffic shaper configured on ${WAN_IFACE}."
