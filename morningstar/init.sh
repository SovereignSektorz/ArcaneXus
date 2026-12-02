# MorningStar interactive shell integration. Safe to source repeatedly.
export PATH="$HOME/.local/bin:$PATH"
morningstar() { python3 "$HOME/.local/share/morningstar/morningstar.py" "$@"; }
whoami() { morningstar whoami; }
sigil() { morningstar sigil "$@"; }
dawn() { morningstar dawn "$@"; }
banter() { morningstar banter "$@"; }
threat() { morningstar threat "$@"; }
rain() { morningstar rain "$@"; }
uptime() { morningstar uptime "$@"; }
about() { morningstar about "$@"; }
confess() { morningstar confess "$@"; }
_morningstar_complete() {
  local cur="${COMP_WORDS[COMP_CWORD]}"
  COMPREPLY=( $(compgen -W "boot status whoami sigil dawn banter threat rain uptime about confess confessions location" -- "$cur") )
}
complete -F _morningstar_complete morningstar
PS1='\n\[\e[38;5;220m\]morningstar // lucifer embodied\[\e[0m\] \[\e[38;5;245m\]|\[\e[0m\] \[\e[38;5;214m\]surdemise@morningstar:\w\$\[\e[0m\] '
if [[ $- == *i* ]] && [[ -z "${MORNINGSTAR_BOOTED:-}" ]]; then
  export MORNINGSTAR_BOOTED=1
  morningstar boot
fi
