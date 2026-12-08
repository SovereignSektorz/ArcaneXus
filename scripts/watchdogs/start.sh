#!/data/data/com.termux/files/usr/bin/bash
set -eu
ROOT="$HOME/ArcaneXus"
PID="$ROOT/05_Runtime/WatchdogsFabric/watchdog.pid"
LOG="$ROOT/logs/watchdogs.log"
mkdir -p "$ROOT/logs"
if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
  echo "Watchdogs already running: $(cat "$PID")"
  exit 0
fi
rm -f "$PID"
cd "$ROOT/05_Runtime/WatchdogsFabric"
nohup python watchdog.py --interval 90 >> "$LOG" 2>&1 </dev/null &
echo "$!" > "$PID"
sleep 1
if kill -0 "$(cat "$PID")" 2>/dev/null; then
  echo "Watchdogs observer started: $(cat "$PID")"
else
  rm -f "$PID"
  echo "Watchdogs failed to start; inspect $LOG" >&2
  exit 1
fi
