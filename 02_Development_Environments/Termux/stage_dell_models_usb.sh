#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

ROOT="$HOME/storage/shared/ArcaneXus_USB_Transfer"
mkdir -p "$ROOT/models"/{code,reasoning,vision,embeddings} "$ROOT/tools"
LOG="$ROOT/download.log"
exec > >(tee -a "$LOG") 2>&1

fetch_verified() {
  local repo="$1" file="$2" dest="$3" size="$4" sha="$5"
  local url="https://huggingface.co/$repo/resolve/main/$file?download=true"
  local tmp="${dest}.part"
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" ]]; then
    if [[ "$(stat -c %s "$dest")" == "$size" ]] && echo "$sha  $dest" | sha256sum -c -; then
      echo "ALREADY VERIFIED: $dest"
      return 0
    fi
    echo "Existing file failed verification; preserving it as .bad"
    mv "$dest" "${dest}.bad"
  fi
  echo "DOWNLOADING: $file"
  curl --fail --location --retry 5 --retry-all-errors --retry-delay 4 --continue-at - \
    --user-agent "ArcaneXus-USB-Model-Stager/1.0" --output "$tmp" "$url"
  local got
  got="$(stat -c %s "$tmp")"
  if [[ "$got" != "$size" ]]; then
    echo "SIZE MISMATCH: expected $size got $got; partial retained at $tmp"
    return 1
  fi
  echo "$sha  $tmp" | sha256sum -c -
  mv "$tmp" "$dest"
  echo "VERIFIED: $dest"
}

echo "ArcaneXus model staging started: $(date -Is)"
echo "Target: $ROOT"
df -h "$HOME" "$ROOT"

# Coding model: bartowski Q4_K_M, exact file hash from Hugging Face LFS metadata.
fetch_verified "bartowski/Qwen2.5-Coder-7B-Instruct-GGUF" \
  "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf" \
  "$ROOT/models/code/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf" \
  "4683074336" "1664fccab734674a50763490a8c6931b70e3f2f8ec10031b54806d30e5f956b6"

# Reasoning model: DeepSeek-R1 distilled to Qwen 7B.
fetch_verified "bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF" \
  "DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf" \
  "$ROOT/models/reasoning/DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf" \
  "4683073504" "731ece8d06dc7eda6f6572997feb9ee1258db0784827e642909d9b565641937b"

# Vision model and its required multimodal projector.
fetch_verified "Qwen/Qwen3-VL-4B-Instruct-GGUF" \
  "Qwen3VL-4B-Instruct-Q4_K_M.gguf" \
  "$ROOT/models/vision/Qwen3VL-4B-Instruct-Q4_K_M.gguf" \
  "2497281664" "66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a"
fetch_verified "Qwen/Qwen3-VL-4B-Instruct-GGUF" \
  "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf" \
  "$ROOT/models/vision/mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf" \
  "453974304" "30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d"

# Small embedding model.
fetch_verified "nomic-ai/nomic-embed-text-v1.5-GGUF" \
  "nomic-embed-text-v1.5.Q4_K_M.gguf" \
  "$ROOT/models/embeddings/nomic-embed-text-v1.5.Q4_K_M.gguf" \
  "84106624" "d4e388894e09cf3816e8b0896d81d265b55e7a9fff9ab03fe8bf4ef5e11295ac"

(
  cd "$ROOT/models"
  find . -type f -name '*.gguf' -print0 | sort -z | xargs -0 sha256sum > "$ROOT/MODEL_SHA256SUMS"
)
cat > "$ROOT/README_USB.txt" <<'EOF'
ARCANEXUS USB MODEL BUNDLE
Connect the XCover by USB and choose File Transfer (MTP).
Open the phone's shared storage, then ArcaneXus_USB_Transfer.
Copy the complete folder to the Dell before importing.
The models in this bundle are staged for Dell inference; they are not intended
to be loaded on the low-RAM XCover.
Models: Qwen2.5-Coder 7B, DeepSeek-R1 Distill Qwen 7B,
Qwen3-VL 4B plus mmproj, and Nomic Embed Text v1.5.
Verify with: sha256sum -c MODEL_SHA256SUMS (from the models folder,
using paths adjusted to the checksum file location if necessary).
EOF
echo "STAGING COMPLETE"
find "$ROOT/models" -type f -name '*.gguf' -printf '%P %s bytes\n' | sort
df -h "$HOME" "$ROOT"
