# ArcaneXus XCover shell integration.
# Sourced by ~/.bashrc. Local commands do not require internet access.

export ARC_ROOT="$HOME/ArcaneXus"
export ARC_MODELS="$ARC_ROOT/08_Models"
export PATH="$HOME/.local/bin:$PATH"

alias a='ax'
alias axroot='cd "$ARC_ROOT"'
alias xcover='cd "$ARC_ROOT"'
alias axedge='proot-distro login debian'
alias axidentity='anx-identity status'
alias axbackup='anx-identity backup'
alias axlogin='anx-identity login'
alias axdriveaudit='cd "$ARC_ROOT" && bash tools/ax_drive_sync.sh audit'
alias axdriveplan='cd "$ARC_ROOT" && bash tools/ax_drive_sync.sh plan'
alias termuxhome='cd "$HOME"'
alias axstart='sv up sshd ssh-agent && cd "$ARC_ROOT" && ax'

# Local GGUF model launchers (interactive llama.cpp sessions).
alias mgen='ax-models general'
alias mcode='ax-models code'
alias mexp='ax-models experimental'
alias mgenask='ax-models ask general'
alias mcodeask='ax-models ask code'
alias mexpask='ax-models ask experimental'
alias mverify='ax models list'

# MorningStar local reasoning interface.
alias ms='ax morningstar chat'
alias msstatus='ax morningstar status'
alias msroles='ax morningstar roles'
alias msask='ax morningstar ask'
alias mscouncil='ax morningstar council'
alias msmemory='ax morningstar memory'

# Dell terminal and diagnostics. Dell requires a reachable LAN/VPN route.
alias dell='ax dell connect'
alias dellterminal='ax dell connect'
alias dellstatus='dell-status'
alias dellsetup='ax dell setup'
alias dellkey='ax dell copy-key'

# XCover SSH service controls (phone-side inbound SSH).
alias sshon='sv up sshd ssh-agent'
alias sshoff='sv down sshd ssh-agent'
alias sshstatus='sv status sshd ssh-agent'

# Offline health check; performs no network calls or mutations.
alias axcheck='ax-offline'
alias axdoctor='ax doctor'

mkcd() { mkdir -p -- "$1" && cd -- "$1"; }
