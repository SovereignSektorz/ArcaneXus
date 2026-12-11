#!/usr/bin/env bash
# ==============================================================================
# Script Name: dynamic_dns_ingress_tunnel.sh
# Purpose:     Publish Private Sovereign Services to Public Ingress
# Providers:   DuckDNS + Cloudflare Zero Trust Tunnel
# ==============================================================================

set -euo pipefail

DUCKDNS_DOMAIN="${DUCKDNS_DOMAIN:-arcanexus-gateway}"
DUCKDNS_TOKEN="${DUCKDNS_TOKEN:-SET_DUCKDNS_TOKEN}"

log() {
    echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] $*"
}

update_duckdns() {
    if [[ "$DUCKDNS_TOKEN" == "SET_DUCKDNS_TOKEN" ]]; then
        log "[DuckDNS] Skipping update: Token not configured."
        return 0
    fi
    local resp
    resp=$(curl -sS --max-time 10 "https://www.duckdns.org/update?domains=${DUCKDNS_DOMAIN}&token=${DUCKDNS_TOKEN}&ip=" || echo "ERR")
    log "[DuckDNS] Ingress IP update result: ${resp}"
}

case "${1:-sync}" in
    sync)
        update_duckdns
        ;;
    daemon)
        while true; do
            update_duckdns
            sleep 300
        done
        ;;
    *)
        echo "Usage: $0 {sync|daemon}"
        exit 1
        ;;
esac
