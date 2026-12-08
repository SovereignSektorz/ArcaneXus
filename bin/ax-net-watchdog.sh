#!/data/data/com.termux/files/usr/bin/bash
set -uo pipefail
ARC="${ARC_ROOT:-/data/data/com.termux/files/home/ArcaneXus}"
PREFIX_T="/data/data/com.termux/files/usr"
STATE="$ARC/state"; LOG="$ARC/logs/net"; mkdir -p "$LOG" "$STATE"
log(){ printf '%s %s\n' "$(date -Is)" "$*" >> "$LOG/watchdog.log"; }

# single instance
exec 9>"$STATE/.axnet.lock"
if ! flock -n 9; then log "another watchdog holds the lock; exiting"; exit 0; fi

probe(){
  curl -fsS --max-time 5 http://connectivitycheck.gstatic.com/generate_204 >/dev/null 2>&1 && return 0
  curl -fsS --max-time 5 https://1.1.1.1/cdn-cgi/trace >/dev/null 2>&1 && return 0
  ping -c1 -W2 1.1.1.1 >/dev/null 2>&1 && return 0
  return 1
}
dns_ok(){
  python3 -c 'import socket; socket.getaddrinfo("github.com", 443)' >/dev/null 2>&1
}
pin_resolv(){
  f="$PREFIX_T/etc/resolv.conf"
  want='nameserver 1.1.1.1
nameserver 9.9.9.9
nameserver 8.8.8.8
options timeout:2 attempts:2'
  [ "$(cat "$f" 2>/dev/null)" = "$want" ] || printf '%s\n' "$want" > "$f" 2>/dev/null || true
}
ensure_tunnel(){
  if [ -f "$STATE/cf_token" ] && [ "$(wc -c < "$STATE/cf_token")" -gt 20 ] \
     && ! pgrep -f "cloudflared tunnel" >/dev/null 2>&1; then
    log "starting cloudflared"
    nohup cloudflared tunnel --no-autoupdate --retries 10 \
      run --token "$(cat "$STATE/cf_token")" >> "$LOG/cloudflared.log" 2>&1 &
  fi
  # tailscale: start daemon if present; NEVER reset/up in a loop.
  # Logged-out state needs one interactive `tailscale up` by Michael.
  if command -v tailscaled >/dev/null 2>&1 \
     && ! pgrep -x tailscaled >/dev/null 2>&1; then
    log "starting tailscaled (userspace)"
    nohup tailscaled --tun=userspace-networking >> "$LOG/tailscaled.log" 2>&1 &
  fi
}
termux-wake-lock 2>/dev/null || true
log "watchdog up pid $$"
backoff=2; down_since=0
while :; do
  pin_resolv
  if probe && dns_ok; then
    [ "$down_since" -ne 0 ] && log "connectivity restored after $(( $(date +%s) - down_since ))s"
    down_since=0; backoff=2
    ensure_tunnel
    date +%s > "$STATE/.net_last_ok"
    sleep 30
  else
    [ "$down_since" -eq 0 ] && down_since=$(date +%s)
    log "connectivity down for $(( $(date +%s) - down_since ))s, backoff=${backoff}s (no radio cycling)"
    sleep "$backoff"
    backoff=$(( backoff * 2 )); [ "$backoff" -gt 120 ] && backoff=120
  fi
done
