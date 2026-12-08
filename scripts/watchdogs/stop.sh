#!/data/data/com.termux/files/usr/bin/bash
set -eu
PID="$HOME/ArcaneXus/05_Runtime/WatchdogsFabric/watchdog.pid"
if [ -f "$PID" ]; then
  P="$(cat "$PID")"
  kill "$P" 2>/dev/null || true
  rm -f "$PID"
  echo "Stop signal sent to Watchdogs PID $P"
else
  echo "Watchdogs PID file not found"
fi
