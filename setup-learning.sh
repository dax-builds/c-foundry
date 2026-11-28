#!/usr/bin/env bash
# Copy this file into a new learning folder and run: bash setup-learning.sh
set -euo pipefail
umask 077

for item in src bin include grind debug .cform-layout; do
  if [[ -L "$item" ]]; then
    printf 'Refusing a symbolic link at %s\n' "$item" >&2
    exit 1
  fi
done
if [[ ! -f .cform-layout && -n "$(compgen -G 'week_[0-9][0-9]' || true)" ]]; then
  printf 'This folder already contains legacy week folders. Use a new folder to preserve your work.\n' >&2
  exit 1
fi
mkdir -p -- src bin include grind debug
if [[ ! -e .cform-layout ]]; then
  (set -o noclobber; printf 'organized-v1\n' > .cform-layout)
fi
if [[ ! -f .cform-layout || "$(<.cform-layout)" != organized-v1 ]]; then
  printf 'Unrecognized .cform-layout file\n' >&2
  exit 1
fi
for folder in grind debug; do
  if [[ ! -e "$folder/README.md" && ! -L "$folder/README.md" ]]; then
    if [[ "$folder" == grind ]]; then
      (set -o noclobber; printf '# Learning notes\n\nFor each exercise, write your plan, a test case, and what you can now explain.\n' > grind/README.md)
    else
      (set -o noclobber; printf '# Debugging notes\n\nRecord the symptom, smallest reproduction, suspected cause, fix, and retest.\n' > debug/README.md)
    fi
  fi
done
printf 'C Foundry workspace ready at %s\n' "$PWD"
printf 'Launch with your C Foundry start.sh followed by --workspace "%s".\n' "$PWD"
