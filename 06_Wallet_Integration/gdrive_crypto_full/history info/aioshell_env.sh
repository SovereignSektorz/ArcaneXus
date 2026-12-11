#!/usr/bin/env bash
# ==============================================================================
# ArcaneXus MorningStar AiOsHeLL - Terminal Environment & Aliases
# Target OS: Debian 13 (Trixie) amd64 | Authority: Michael Joseph Sandford
# ==============================================================================

export SOVEREIGN_NODE_ID="1121"
export SOVEREIGN_IDENTITY="MICHAEL_11211994_BASE_SECURE"
export SOVEREIGN_SEAL="1121110710060318"
export SOVEREIGN_ROOT="/opt/arcanexus"
export SOVEREIGN_DEV_SHM="/dev/shm"
export SOVEREIGN_LOG="/var/log/arcanexus"

ANX_SUITE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${ANX_SUITE_DIR}/01_aioshell:${PATH}"

alias aioshell="python3 ${ANX_SUITE_DIR}/01_aioshell/aioshell_cli.py"
alias ms-status="aioshell -c 'isp_status'"
alias ms-mesh="aioshell -c 'mesh_status'"
alias ms-balance="aioshell -c 'balance'"
alias ms-potel="aioshell -c 'potel'"
alias ms-sync="aioshell -c 'workspace_sync'"
alias anx-commit="python3 ${ANX_SUITE_DIR}/02_tokenomics_ledger/anx_commit_pipeline.py"
alias anx-ledger="python3 ${ANX_SUITE_DIR}/02_tokenomics_ledger/anx_merkle_ledger.py"
alias anx-drift="python3 ${ANX_SUITE_DIR}/02_tokenomics_ledger/anx_laplacian_guard.py"

echo "[+] ArcaneXus MorningStar AiOsHeLL environment loaded (Node 1121 Root)."
