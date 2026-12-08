#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
BASE="$HOME/ArcaneXus"; MODEL="$BASE/08_Models/code/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf"
LOG="$BASE/logs"; mkdir -p "$LOG"
[ -x "$PREFIX/bin/llama-server" ] || { echo "llama-server missing; Termux package llama-cpp is required."; exit 1; }
[ -s "$MODEL" ] || { echo "Local 0.5B GGUF missing: $MODEL"; exit 1; }
source "$BASE/scripts/xcover_edge.env"
AVAILABLE="$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)"
FLOOR="${EDGE_MIN_AVAILABLE_KB:-850000}"
if [ -z "$AVAILABLE" ] || [ "$AVAILABLE" -lt "$FLOOR" ]; then
 echo "START BLOCKED: MemAvailable=${AVAILABLE:-unknown} kB; required=${FLOOR} kB."
 echo "No model process started. Close background apps and retry."; exit 20
fi
command -v tmux >/dev/null || { echo "tmux missing."; exit 1; }
command -v termux-wake-lock >/dev/null && termux-wake-lock || true
tmux kill-session -t anx_edge 2>/dev/null || true
tmux new-session -d -s anx_edge -n llama
tmux send-keys -t anx_edge:llama "$PREFIX/bin/llama-server -m '$MODEL' --alias qwen-edge-0.5b --host 127.0.0.1 --port 1131 -c 1024 -t 2 -tb 2 -np 1 > '$LOG/llama-server.log' 2>&1" C-m
echo "Waiting for local model..."
READY=0
for _ in $(seq 1 30); do
 if python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:1131/health',timeout=1).read()" >/dev/null 2>&1; then READY=1; break; fi
 sleep 1
done
if [ "$READY" -ne 1 ]; then
 echo "llama-server failed. Log tail:"; tail -40 "$LOG/llama-server.log" 2>/dev/null || true
 tmux kill-session -t anx_edge 2>/dev/null || true; exit 21
fi
tmux new-window -t anx_edge -n bridge
tmux send-keys -t anx_edge:bridge "source '$BASE/scripts/xcover_edge.env'; python '$BASE/scripts/xcover_hybrid_bridge.py' >> '$LOG/xcover-bridge.log' 2>&1" C-m
echo "Edge AI running: llama 127.0.0.1:1131; bridge 127.0.0.1:1124."
