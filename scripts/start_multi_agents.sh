#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SESSION_NAME="${1:-ticket12306-agents}"
WORKTREE_ROOT="${CODEX_MULTI_AGENT_ROOT:-$HOME/.config/superpowers/worktrees/ticket12306}"
TMUX_SOCKET="${CODEX_MULTI_AGENT_SOCKET:-$WORKTREE_ROOT/tmux.sock}"
RUNNER="$ROOT/scripts/run_codex_agent.sh"
PROMPTS_DIR="$ROOT/.github/prompts"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

ensure_repo_ready() {
  git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null
  git -C "$ROOT" rev-parse --verify HEAD >/dev/null
}

ensure_worktree() {
  local role="$1"
  local branch="$2"
  local path="$3"

  if [ -e "$path/.git" ]; then
    return 0
  fi

  mkdir -p "$WORKTREE_ROOT"

  if git -C "$ROOT" show-ref --verify --quiet "refs/heads/$branch"; then
    git -C "$ROOT" worktree add "$path" "$branch"
  else
    git -C "$ROOT" worktree add "$path" -b "$branch"
  fi

  printf 'Prepared %s worktree at %s\n' "$role" "$path"
}

build_tmux_cmd() {
  local role="$1"
  local workdir="$2"
  local sandbox="$3"
  local prompt="$4"
  printf '%q ' "$RUNNER" "$role" "$workdir" "$sandbox" "$prompt"
}

launch_window() {
  local target="$1"
  local name="$2"
  local role="$3"
  local workdir="$4"
  local sandbox="$5"
  local prompt="$6"
  local cmd
  cmd="$(build_tmux_cmd "$role" "$workdir" "$sandbox" "$prompt")"

  if [ -z "$target" ]; then
    tmux -S "$TMUX_SOCKET" new-session -d -s "$SESSION_NAME" -n "$name" "$cmd"
  else
    tmux -S "$TMUX_SOCKET" new-window -t "$target" -n "$name" "$cmd"
  fi
}

require_cmd git
require_cmd tmux
require_cmd codex
ensure_repo_ready
mkdir -p "$WORKTREE_ROOT"

PLANNER_DIR="$WORKTREE_ROOT/planner"
CODER_DIR="$WORKTREE_ROOT/coder"
TESTER_DIR="$WORKTREE_ROOT/tester"
DOCS_DIR="$WORKTREE_ROOT/docs"

ensure_worktree planner "codex/planner" "$PLANNER_DIR"
ensure_worktree coder "codex/coder" "$CODER_DIR"
ensure_worktree tester "codex/tester" "$TESTER_DIR"
ensure_worktree docs "codex/docs" "$DOCS_DIR"

PLANNER_PROMPT="$PROMPTS_DIR/project-planner.prompt.md"
CODER_PROMPT="$PROMPTS_DIR/project-coder.prompt.md"
TESTER_PROMPT="$PROMPTS_DIR/project-tester.prompt.md"
DOCS_PROMPT="$PROMPTS_DIR/project-docs.prompt.md"

if tmux -S "$TMUX_SOCKET" has-session -t "$SESSION_NAME" 2>/dev/null; then
  echo "tmux session already exists: $SESSION_NAME" >&2
  echo "Attach with: tmux -S $TMUX_SOCKET attach -t $SESSION_NAME"
  exit 0
fi

launch_window "" planner planner "$PLANNER_DIR" workspace-write "$PLANNER_PROMPT"
launch_window "$SESSION_NAME" coder coder "$CODER_DIR" workspace-write "$CODER_PROMPT"
launch_window "$SESSION_NAME" tester tester "$TESTER_DIR" workspace-write "$TESTER_PROMPT"
launch_window "$SESSION_NAME" docs docs "$DOCS_DIR" workspace-write "$DOCS_PROMPT"

tmux -S "$TMUX_SOCKET" select-window -t "$SESSION_NAME:planner"

cat <<EOF
Started tmux session: $SESSION_NAME

Windows:
- planner -> $PLANNER_DIR
- coder   -> $CODER_DIR
- tester  -> $TESTER_DIR
- docs    -> $DOCS_DIR

Attach with:
tmux -S $TMUX_SOCKET attach -t $SESSION_NAME
EOF
