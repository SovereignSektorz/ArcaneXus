#!/usr/bin/env bash
set +e
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
OUT="$HOME/ArcaneXus/truth/shell-env-$TS.txt"; mkdir -p "$HOME/ArcaneXus/truth"
{
echo "=== SHELL ENV FIX $TS ==="
cp ~/.arcanexus_env ~/.arcanexus_env.bak-$TS 2>/dev/null
grep -v -E '^export (ARC_ROOT|ARCANEXUS_ROOT)=' ~/.arcanexus_env > /tmp/env.tmp 2>/dev/null
{ echo "export ARC_ROOT=$HOME/ArcaneXus"; echo "export ARCANEXUS_ROOT=$HOME/ArcaneXus"; cat /tmp/env.tmp; } > ~/.arcanexus_env
echo "env roots -> $HOME/ArcaneXus"
ls -d "$HOME/ArcaneXus" "$HOME/arcanexus_ops" 2>&1
bash -n ~/.bashrc && echo "bashrc syntax ok"
zsh -n ~/.zshrc 2>/dev/null && echo "zshrc syntax ok"
grep -c 'arcanexus_env' ~/.zshrc ~/.bashrc
echo "shell: $SHELL"
} 2>&1 | tee "$OUT"
rclone copy "$OUT" gdrive: 2>/dev/null && echo "reported: $(basename "$OUT")"
