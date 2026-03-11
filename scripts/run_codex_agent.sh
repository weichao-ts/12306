#!/usr/bin/env bash

set -euo pipefail

if [ "$#" -ne 4 ]; then
  echo "Usage: $0 <role> <workdir> <sandbox> <prompt-file>" >&2
  exit 1
fi

ROLE="$1"
WORKDIR="$2"
SANDBOX="$3"
PROMPT_FILE="$4"

if ! command -v codex >/dev/null 2>&1; then
  echo "codex command not found" >&2
  exit 1
fi

if [ ! -d "$WORKDIR" ]; then
  echo "workdir not found: $WORKDIR" >&2
  exit 1
fi

if [ ! -f "$PROMPT_FILE" ]; then
  echo "prompt file not found: $PROMPT_FILE" >&2
  exit 1
fi

PROMPT="$(cat "$PROMPT_FILE")"

cd "$WORKDIR"
printf 'Starting %s agent in %s\n' "$ROLE" "$WORKDIR"
exec codex --no-alt-screen -s "$SANDBOX" -a on-request -C "$WORKDIR" "$PROMPT"
