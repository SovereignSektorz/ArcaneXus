#!/data/data/com.termux/files/usr/bin/bash
set -eu
ROOT="$HOME/ArcaneXus"
SESSION="anx"
if ! command -v tmux >/dev/null 2>&1; then echo "ERROR: tmux is not installed" >&2; exit 1; fi
if ! tmux has-session -t "$SESSION" 2>/dev/null; then tmux new-session -d -s "$SESSION" -n bootstrap; fi
if ! tmux list-windows -t "$SESSION" -F '#W' 2>/dev/null | grep -Fxq 'morningstar-voice'; then
  tmux new-window -d -t "$SESSION" -n morningstar-voice "$HOME/start_arcane_voice.sh"
fi
tmux kill-window -t "$SESSION:bootstrap" 2>/dev/null || true
echo "ArcaneXus session: $SESSION"
tmux list-windows -t "$SESSION" -F '#I #W command=#{pane_current_command} dead=#{pane_dead}'
