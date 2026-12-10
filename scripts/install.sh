#!/usr/bin/env bash
# Install the ticket-writer skill for your coding agents.
#
#   ./scripts/install.sh              # detect agents and install for each
#   ./scripts/install.sh --claude     # Claude Code only (~/.claude/skills)
#   ./scripts/install.sh --agents     # Codex, Cursor, Gemini CLI, OpenCode (~/.agents/skills)
#   ./scripts/install.sh --copilot    # GitHub Copilot (~/.copilot/skills)
#   ./scripts/install.sh --project    # into this repo (.claude/skills and .agents/skills) to share with your team,
#                                     # plus a one-line pointer in AGENTS.md and CLAUDE.md (skip with --no-agent-docs)
#   ./scripts/install.sh --dir PATH   # any skills folder
#   ./scripts/install.sh --link       # symlink instead of copy (handy when developing the skill)
#   ./scripts/install.sh --uninstall  # remove from the chosen targets
#
# Works from a clone, or piped from curl:
#   curl -fsSL https://raw.githubusercontent.com/marqfiq/ticket-writer/main/scripts/install.sh | bash

set -euo pipefail

SKILL_NAME="ticket-writer"
REPO_URL="https://github.com/marqfiq/ticket-writer.git"

targets=()
mode="copy"
action="install"
project=0
agent_docs=1
BLOCK_START="<!-- ticket-writer:start -->"
BLOCK_END="<!-- ticket-writer:end -->"
POINTER="When writing, filing, splitting or improving a ticket, issue, bug report or user story, use the ticket-writer skill. Team settings are in \`.ticket-writer.yml\`."

# Agents use skills more reliably when the project's instruction file names them.
add_agent_docs() {
  local f sep
  for f in AGENTS.md CLAUDE.md; do
    if [[ -f "$f" ]] && grep -qF "$BLOCK_START" "$f"; then
      continue
    fi
    sep=""
    if [[ -s "$f" ]]; then sep=$'\n'; fi
    printf '%s%s\n## Tickets\n\n%s\n%s\n' "$sep" "$BLOCK_START" "$POINTER" "$BLOCK_END" >> "$f"
    echo "Added a ticket-writer pointer to $f"
  done
}

remove_agent_docs() {
  local f tmp
  for f in AGENTS.md CLAUDE.md; do
    if [[ -f "$f" ]] && grep -qF "$BLOCK_START" "$f"; then
      tmp="$(mktemp)"
      awk -v s="$BLOCK_START" -v e="$BLOCK_END" '$0==s{skip=1;next} $0==e{skip=0;next} !skip' "$f" > "$tmp"
      mv "$tmp" "$f"
      if ! grep -q '[^[:space:]]' "$f"; then rm -f "$f"; fi
      echo "Removed the ticket-writer pointer from $f"
    fi
  done
}

usage() { sed -n '2,16p' "${BASH_SOURCE[0]:-$0}" 2>/dev/null | sed 's/^# \{0,1\}//'; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --claude)    targets+=("$HOME/.claude/skills") ;;
    --agents)    targets+=("$HOME/.agents/skills") ;;
    --copilot)   targets+=("$HOME/.copilot/skills") ;;
    --project)   targets+=("$PWD/.claude/skills" "$PWD/.agents/skills"); project=1 ;;
    --no-agent-docs) agent_docs=0 ;;
    --all)       targets+=("$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.copilot/skills") ;;
    --dir)       shift; targets+=("${1:?--dir needs a path}") ;;
    --link)      mode="link" ;;
    --uninstall) action="uninstall" ;;
    -h|--help)   usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
  shift
done

# Auto-detect when no target was given.
if [[ ${#targets[@]} -eq 0 ]]; then
  [[ -d "$HOME/.claude" ]] && targets+=("$HOME/.claude/skills")
  if [[ -d "$HOME/.codex" || -d "$HOME/.cursor" || -d "$HOME/.gemini" || -d "$HOME/.agents" || -d "$HOME/.config/opencode" ]]; then
    targets+=("$HOME/.agents/skills")
  fi
  [[ -d "$HOME/.copilot" ]] && targets+=("$HOME/.copilot/skills")
  if [[ ${#targets[@]} -eq 0 ]]; then
    echo "No agents detected. Installing to ~/.agents/skills (read by Codex, Cursor, Gemini CLI and others)."
    targets+=("$HOME/.agents/skills")
  fi
fi

if [[ "$action" == "uninstall" ]]; then
  for t in "${targets[@]}"; do
    if [[ -e "$t/$SKILL_NAME" || -L "$t/$SKILL_NAME" ]]; then
      rm -rf "${t:?}/$SKILL_NAME"
      echo "Removed $t/$SKILL_NAME"
    fi
  done
  if [[ $project -eq 1 && $agent_docs -eq 1 ]]; then remove_agent_docs; fi
  exit 0
fi

# Find the skill source: this checkout, or a fresh shallow clone.
src=""
script_path="${BASH_SOURCE[0]:-}"
if [[ -n "$script_path" && -f "$script_path" ]]; then
  candidate="$(cd "$(dirname "$script_path")/.." && pwd)/skills/$SKILL_NAME"
  [[ -f "$candidate/SKILL.md" ]] && src="$candidate"
fi
if [[ -z "$src" ]]; then
  if [[ "$mode" == "link" ]]; then
    echo "--link needs a local clone. Run this script from inside the repository." >&2
    exit 1
  fi
  command -v git >/dev/null || { echo "git is required to download the skill." >&2; exit 1; }
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  git clone --depth 1 --quiet "$REPO_URL" "$tmp/repo"
  src="$tmp/repo/skills/$SKILL_NAME"
fi

for t in "${targets[@]}"; do
  mkdir -p "$t"
  dest="$t/$SKILL_NAME"
  rm -rf "$dest"
  if [[ "$mode" == "link" ]]; then
    ln -s "$src" "$dest"
  else
    cp -R "$src" "$dest"
    find "$dest" -name '__pycache__' -type d -prune -exec rm -rf {} +
  fi
  echo "Installed $SKILL_NAME -> $dest"
done

if [[ $project -eq 1 && $agent_docs -eq 1 ]]; then add_agent_docs; fi

cat <<'EOF'

Done. Start a new agent session and try:
  /ticket-writer add a way for users to export reports as CSV
or just ask your agent to "write a ticket for ...".

Optional: copy skills/ticket-writer/assets/ticket-writer.example.yml to .ticket-writer.yml
in your repo to set your tracker, project and team conventions.
EOF
