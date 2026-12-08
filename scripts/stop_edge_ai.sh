#!/data/data/com.termux/files/usr/bin/bash
tmux kill-session -t anx_edge 2>/dev/null || true
command -v termux-wake-unlock >/dev/null 2>&1 && termux-wake-unlock || true
echo "ArcaneXus XCover Edge AI stopped."
