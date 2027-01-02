#!/usr/bin/env bash
# usage: eval_collect_all.sh <list file> <output root>
# List file: one run per line, "session folder|question|condition|repeat|replay file"
# (repeat and replay file are optional; '#' starts a comment).
# Writes <output root>/<question>_<condition>[_r<repeat>]/ and prints one line per run.
# If <session folder>/status.txt or report.md exists, it is passed on and sanitised.
set -u
[ $# -eq 2 ] || { echo "usage: $0 <list file> <output root>" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
command -v cygpath >/dev/null 2>&1 && here=$(cygpath -m "$here")
rc=0
while IFS='|' read -r dir q c r replay || [ -n "${dir:-}" ]; do
  dir=${dir%$'\r'}; r=${r:-1}; r=${r%$'\r'}; replay=${replay:-}; replay=${replay%$'\r'}
  case "$dir" in ''|'#'*) continue;; esac
  name="${q}_${c}"; [ "$r" -gt 1 ] && name="${name}_r${r}"
  extra=()
  [ -f "$dir/status.txt" ] && extra+=(--status-file "$dir/status.txt")
  [ -f "$dir/report.md" ] && extra+=(--report-file "$dir/report.md")
  [ -n "$replay" ] && extra+=(--replay-file "$replay")
  python -I "$here/eval_collect.py" "$dir" "$2/$name" --question "$q" --condition "$c" --repeat "$r" ${extra[@]+"${extra[@]}"} </dev/null \
    || { echo "$name FAILED"; rc=1; }
done < "$1"
exit $rc
