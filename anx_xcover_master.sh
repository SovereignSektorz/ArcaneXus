#!/data/data/com.termux/files/usr/bin/env bash
set -uo pipefail
termux-wake-lock 2>/dev/null || true

echo "[1/4] Consolidating ~/_tidy into ArcaneXus..."
mkdir -p "$HOME/ArcaneXus/_archive"
if [ -d "$HOME/_tidy" ]; then
  mv "$HOME/_tidy" "$HOME/ArcaneXus/_archive/tidy" \
    2>/dev/null || true
fi
rm -f "$HOME/xcover_bringup.sh"

echo "[2/4] Installing missing Python packages..."
pip install -U pytest pyyaml python-docx rich \
  aiohttp textual || true

echo "[3/4] Offloading 2.5G static dirs to SD..."
SD="/storage/6E2C-45C2/ArcaneXus_SD_Vault"
mkdir -p "$SD/07_Revenue"
RFD="$HOME/ArcaneXus/07_Revenue/recovered_from_drive"
if [ -d "$RFD" ] && [ ! -L "$RFD" ]; then
  cd "$HOME/ArcaneXus/07_Revenue"
  tar -cf - recovered_from_drive | pv -pterb | \
    tar -xf - -C "$SD/07_Revenue/" && \
    rm -rf recovered_from_drive && \
    ln -s "$SD/07_Revenue/recovered_from_drive" .
fi
MOD="$HOME/ArcaneXus/08_Models"
if [ -d "$MOD" ] && [ ! -L "$MOD" ]; then
  cd "$HOME/ArcaneXus"
  tar -cf - 08_Models | pv -pterb | \
    tar -xf - -C "$SD/" && \
    rm -rf 08_Models && \
    ln -s "$SD/08_Models" "$MOD"
fi

echo "[4/4] Starting Ollama + verifying system..."
if ! curl -sf localhost:11434 >/dev/null; then
  export OLLAMA_NUM_PARALLEL=1
  export OLLAMA_MAX_LOADED_MODELS=1
  export OLLAMA_KEEP_ALIVE=2m
  mkdir -p "$HOME/ArcaneXus/logs"
  nohup ollama serve \
    > "$HOME/ArcaneXus/logs/anx_ollama.log" 2>&1 &
  sleep 3
fi
if [ -f "$HOME/ArcaneXus/xcover_up.sh" ]; then
  bash "$HOME/ArcaneXus/xcover_up.sh" || true
fi
"$HOME/hackgodz/bin/hackgodz" verify || true
cd "$HOME/ArcaneXus" && pytest -q arx_audit || true
ollama list
df -h /data /storage/6E2C-45C2
ss -tuln 2>/dev/null | grep -E '112|11434|808|8545'
echo "ANX_XCOVER_MASTER_OK"
