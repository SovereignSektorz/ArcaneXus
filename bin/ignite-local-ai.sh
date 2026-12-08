#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$HOME/ArcaneXus"
MODEL="$ROOT/08_Models/general/Qwen3-0.6B.Q4_K_M.gguf"
LOGDIR="$HOME/.cache/arcanexus"
PIDFILE="$LOGDIR/llama-server-8080.pid"
LOG="$LOGDIR/llama-server-8080.log"
HOST="127.0.0.1"
PORT="8080"
mkdir -p "$LOGDIR"
command -v llama-server >/dev/null || { echo "llama-server is not installed" >&2; exit 1; }
test -r "$MODEL" || { echo "Model missing: $MODEL" >&2; exit 1; }
if curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
  echo "Local AI already healthy at http://$HOST:$PORT"
  exit 0
fi
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "Server process exists but health endpoint is not ready; inspect $LOG" >&2
  exit 1
fi
nohup llama-server -m "$MODEL" --host "$HOST" --port "$PORT" -c 1024 -t 4 -b 128 -ub 64 --no-warmup --reasoning off --reasoning-format none >"$LOG" 2>&1 </dev/null &
PID=$!
printf '%s\n' "$PID" > "$PIDFILE"
for i in $(seq 1 90); do
  if curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
    echo "Local AI ready: http://$HOST:$PORT"
    echo "Model: Qwen3-0.6B Q4_K_M"
    echo "PID: $PID"
    echo "Health: PASS"
    exit 0
  fi
  if ! kill -0 "$PID" 2>/dev/null; then
    echo "llama-server exited during startup; log: $LOG" >&2
    tail -80 "$LOG" >&2
    exit 1
  fi
  sleep 2
done
echo "Startup timed out; inspect $LOG" >&2
exit 1
