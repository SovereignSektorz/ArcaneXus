#!/data/data/com.termux/files/usr/bin/bash
set -u
source "$HOME/ArcaneXus/.anx_ollama_env"
MODEL="morningstar-abliterated"
BRIDGE_URL="http://127.0.0.1:1124"
WAKELOCK=0
termux-wake-lock >/dev/null 2>&1 && WAKELOCK=1
cleanup() {
  if [ "$WAKELOCK" -eq 1 ]; then termux-wake-unlock >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT INT TERM

say() {
  printf '%s\n' "$1"
  termux-tts-speak -r 1.1 "$1" >/dev/null 2>&1 || echo "TTS failed; check Termux:API permissions."
}

echo "MorningStar voice loop ready. Say exit or quit to stop."
while true; do
  echo "[MorningStar Listening...]"
  PROMPT="$(termux-speech-to-text 2>/dev/null || true)"
  if [ -z "${PROMPT//[[:space:]]/}" ] || [ "$PROMPT" = "null" ]; then
    sleep 2
    continue
  fi
  NORMALIZED="$(printf '%s' "$PROMPT" | tr '[:upper:]' '[:lower:]' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
  case "$NORMALIZED" in
    exit|quit|"stop listening")
      echo "Voice loop stopped."
      break
      ;;
    "broker status"|"node health"|"morningstar status"|"status")
      BRIDGE_HEALTH="$(curl -fsS --max-time 3 "$BRIDGE_URL/health" 2>/dev/null || true)"
      OLLAMA_HEALTH="$(curl -fsS --max-time 3 "$OLLAMA_HOST/api/tags" 2>/dev/null || true)"
      if [ -n "$BRIDGE_HEALTH" ] && [ -n "$OLLAMA_HEALTH" ]; then
        say "MorningStar bridge is online. Ollama is online. Active model is $MODEL."
      else
        say "A local service health check failed. No action was executed."
      fi
      continue
      ;;
  esac

  case "$NORMALIZED" in
    audit|audit\ *|sync|sync\ *|snapshot|snapshot\ *|run\ audit*|perform\ sync*|take\ snapshot*)
      say "The bridge supports local inference only. No registered action endpoint is available, so no audit, sync, or snapshot was executed."
      continue
      ;;
  esac

  echo "1121 ROOT: $PROMPT"
  PAYLOAD="$(jq -n --arg p "$PROMPT" '{prompt:$p,mode:"edge"}')" || {
    say "Could not prepare the local request."
    continue
  }
  RESPONSE="$(curl --fail --silent --show-error --max-time 120 "$BRIDGE_URL/ask" \
    -H 'Content-Type: application/json' -d "$PAYLOAD" 2>/dev/null || true)"
  REPLY="$(printf '%s' "$RESPONSE" | jq -r '.response // empty' 2>/dev/null || true)"
  if [ -z "$REPLY" ]; then
    say "MorningStar bridge request failed. No action was executed."
    continue
  fi
  echo "MorningStar: $REPLY"
  termux-tts-speak -r 1.1 "$REPLY" >/dev/null 2>&1 || echo "TTS failed; check Termux:API permissions."
done
