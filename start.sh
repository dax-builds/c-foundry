#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
tools=(python3 gcc ar vim bwrap prlimit systemd-run systemctl)
packages=(python3 build-essential build-essential vim bubblewrap util-linux systemd systemd)
missing=()
install=()
for i in "${!tools[@]}"; do
  if ! command -v "${tools[i]}" >/dev/null 2>&1; then
    missing+=("${tools[i]}")
    case " ${install[*]} " in
      *" ${packages[i]} "*) ;;
      *) install+=("${packages[i]}") ;;
    esac
  fi
done
if (( ${#missing[@]} )); then
  printf 'C Foundry did not start. Missing tools: %s\n' "${missing[*]}" >&2
  printf 'In this Ubuntu terminal, run these commands one at a time:\n\n' >&2
  printf '  sudo apt update\n  sudo apt install %s\n  bash start.sh\n' "${install[*]}" >&2
  exit 1
fi
exec python3 backend/server.py "$@"
