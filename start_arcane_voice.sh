#!/data/data/com.termux/files/usr/bin/bash
set -eu
source "$HOME/ArcaneXus/.anx_ollama_env"
BASE="$HOME/ArcaneXus"
BRIDGE_URL="http://127.0.0.1:1124"
if ! curl -fsS --max-time 2 "$OLLAMA_HOST/api/tags" >/dev/null 2>&1; then
  nohup env OLLAMA_HOST="$OLLAMA_HOST" OLLAMA_MODELS="$OLLAMA_MODELS" OLLAMA_NUM_PARALLEL="$OLLAMA_NUM_PARALLEL" OLLAMA_MAX_LOADED_MODELS="$OLLAMA_MAX_LOADED_MODELS" OLLAMA_KEEP_ALIVE="$OLLAMA_KEEP_ALIVE" ollama serve > "$HOME/ollama.log" 2>&1 </dev/null &
  for i in $(seq 1 30); do
    curl -fsS --max-time 2 "$OLLAMA_HOST/api/tags" >/dev/null 2>&1 && break
    sleep 1
  done
fi
curl -fsS --max-time 2 "$OLLAMA_HOST/api/tags" >/dev/null
if ! curl -fsS --max-time 2 "$BRIDGE_URL/health" >/dev/null 2>&1; then
  nohup env LOCAL_LLAMA_URL="http://127.0.0.1:11434/v1/chat/completions" LOCAL_HEALTH_URL="http://127.0.0.1:11434/api/tags" LOCAL_PORT="11434" LOCAL_MODEL="morningstar-abliterated" BRIDGE_PORT="1124" DELL_ROUTER_URL="http://127.0.0.1:1/disabled" python -u "$BASE/scripts/xcover_hybrid_bridge.py" >> "$BASE/logs/morningstar-bridge-1124.log" 2>&1 </dev/null &
  for i in $(seq 1 15); do
    curl -fsS --max-time 2 "$BRIDGE_URL/health" >/dev/null 2>&1 && break
    sleep 1
  done
fi
curl -fsS --max-time 2 "$BRIDGE_URL/health" >/dev/null
exec python "$BASE/morningstar_voice.py"
