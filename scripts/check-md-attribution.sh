#!/usr/bin/env bash
# Checks the attribution rule from AGENTS.md on STATUS.md files and DECISIONS.md.
#
# Usage:
#   scripts/check-md-attribution.sh              # staged changes (use as a pre-commit hook)
#   scripts/check-md-attribution.sh origin/main  # every change since a revision, e.g. before pushing
#   scripts/check-md-attribution.sh --all        # every line currently in the files
#
# Rules checked, per added line:
#   DECISIONS.md            "- " bullets start with "- [YYYY-MM-DD HH:MM] [@user]"
#   any STATUS.md           "- " bullets (activity logs) start with "- [YYYY-MM-DD HH:MM] [@user]"
#   root STATUS.md tables   rows start with "| @user |" (header, separator, _TBD_ and _None_ rows are ignored)
# Optional pre-commit hook:  ln -s ../../scripts/check-md-attribution.sh .git/hooks/pre-commit
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

PREFIX='^- \[[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}\] \[@[^]]+\]'
ROW='^\| @[^|]+\|'
SKIP_ROW='^\| (Git User|Work|:?-{3}|_TBD_|_None_)'

mode="${1:-staged}"
files=$(git ls-files -- 'DECISIONS.md' 'STATUS.md' '*/STATUS.md')

added_lines() { # file -> lines added (or all lines with --all)
  case "$mode" in
    staged) git diff --cached -U0 -- "$1" | grep -E '^\+[^+]' | cut -c2- || true ;;
    --all)  cat "$1" ;;
    *)      git diff -U0 "$mode" -- "$1" | grep -E '^\+[^+]' | cut -c2- || true ;;
  esac
}

errors=0
for f in $files; do
  [ -f "$f" ] || continue
  while IFS= read -r line; do
    [ -z "$line" ] && continue
    bad=""
    case "$line" in
      "- "*)
        if [ "$f" = "DECISIONS.md" ] || [ "$(basename "$f")" = "STATUS.md" ]; then
          echo "$line" | grep -qE "$PREFIX" || bad="bullet must start with - [YYYY-MM-DD HH:MM] [@user]"
        fi ;;
      "|"*)
        if [ "$f" = "STATUS.md" ]; then
          echo "$line" | grep -qE "$SKIP_ROW" || echo "$line" | grep -qE "$ROW" || bad="row must start with | @user |"
        fi ;;
    esac
    if [ -n "$bad" ]; then
      echo "ERROR $f: $bad"
      echo "      $line" | cut -c1-160
      errors=$((errors + 1))
    fi
  done <<EOF
$(added_lines "$f")
EOF
done

if [ "$errors" -gt 0 ]; then
  echo "$errors attribution problem(s). Set your name with: git config user.name \"Your Name\""
  exit 1
fi
echo "Attribution OK ($mode)."
