#!/data/data/com.termux/files/usr/bin/sh
set -u
P=/data/data/com.termux/files/usr
H=/data/data/com.termux/files/home
ROOT="$H/ArcaneXus"
LOG="$ROOT/logs/watchdog.log"
STATE="$H/.cache/arcanexus/watchdog"
NTFY_CONFIG="$H/.config/arcanexus/watchdog.env"
INTERVAL="${AX_WATCHDOG_INTERVAL:-300}"
export SVDIR="$P/var/service"
mkdir -p "$STATE" "$ROOT/logs"
log(){ printf '%s %s\n' "$(date -Iseconds)" "$*" >> "$LOG"; }
notify(){
  msg="$1"; url=""; token=""
  if [ -r "$NTFY_CONFIG" ]; then
    while IFS='=' read -r key value; do
      case "$key" in NTFY_URL) url="$value";; NTFY_TOKEN) token="$value";; esac
    done < "$NTFY_CONFIG"
  fi
  if [ -n "$url" ]; then
    if [ -n "$token" ]; then
      if curl -fsS --max-time 5 -H "Authorization: Bearer $token" -d "$msg" "$url" >/dev/null 2>&1; then log "ALERT_SENT"; else log "ALERT_DELIVERY_FAILED"; fi
    else
      if curl -fsS --max-time 5 -d "$msg" "$url" >/dev/null 2>&1; then log "ALERT_SENT"; else log "ALERT_DELIVERY_FAILED"; fi
    fi
  else
    log "ALERT_NOT_SENT: configure a private ntfy URL/token in $NTFY_CONFIG"
  fi
}
check(){
  name="$1"; url="$2"; service="$3"; marker="$4"; counter="$STATE/$service.failures"
  body="$(curl -fsS --max-time 3 "$url" 2>/dev/null || true)"
  good=1
  [ -n "$body" ] || good=0
  if [ -n "$marker" ]; then printf '%s' "$body" | grep -q "$marker" || good=0; fi
  if [ "$good" -eq 1 ]; then printf '0\n' > "$counter"; return; fi
  n="$(cat "$counter" 2>/dev/null || echo 0)"; case "$n" in ''|*[!0-9]*) n=0;; esac
  n=$((n + 1)); printf '%s\n' "$n" > "$counter"
  log "FAIL $name consecutive=$n"
  if [ "$n" -ge 2 ]; then
    log "RESTART $service after two failed health checks"
    if [ -d "$SVDIR/$service" ]; then
      sv restart "$service" >> "$LOG" 2>&1 || log "RESTART_FAILED $service"
    elif [ "$service" = "ollama" ]; then
      pkill -f "ollama serve" 2>/dev/null || true
      nohup ollama serve >> "$ROOT/logs/ollama.log" 2>&1 &
      log "RESTARTED_STANDALONE ollama"
    else
      log "RESTART_FAILED $service (no runit dir)"
    fi
    notify "ArcaneXus XCover watchdog restarted $service after repeated $name health-check failures at $(date -Iseconds)"
    printf '0\n' > "$counter"
  fi
}
log "WATCHDOG_STARTED interval=${INTERVAL}s"
while :; do
  check "Ollama" "http://127.0.0.1:11434/api/tags" "ollama" "models"
  check "MorningStar API" "http://127.0.0.1:1121/api/health" "ax-1121" '"status": "ok"'
  sleep "$INTERVAL"
done
