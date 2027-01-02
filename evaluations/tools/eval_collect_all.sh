#!/usr/bin/env bash
# usage: eval_collect_all.sh <list file> <output root> [<inputs folder with Q0NN_input.json>]
# List file: one run per line, "session folder|question|condition|repeat|replay file|attempt|replay agent"
# (repeat, replay file, attempt and agent are optional; '#' starts a comment).
# Writes <output root>/<question>_<condition>_r<repeat>_a<attempt>_<run id>/ and prints one line per run.
# If <session folder>/status.txt or report.md exists, it is passed on and sanitised.
# Exit codes: 0 every run of the list was collected; 1 a run failed; 2 wrong call; 3 no list file;
# 4 the list names no run; 5 a session record, input or replay file is missing.
set -u
[ $# -eq 2 ] || [ $# -eq 3 ] || { echo "usage: $0 <list file> <output root> [<inputs folder>]" >&2; exit 2; }
[ -f "$1" ] || { echo "list file not found" >&2; exit 3; }
here=$(cd "$(dirname "$0")" && pwd)
command -v cygpath >/dev/null 2>&1 && here=$(cygpath -m "$here")
rc=0; listed=0; done_n=0
while IFS='|' read -r dir q c r replay att agent || [ -n "${dir:-}" ]; do
  dir=${dir%$'\r'}; r=${r:-1}; r=${r%$'\r'}; replay=${replay:-}; replay=${replay%$'\r'}
  att=${att:-1}; att=${att%$'\r'}; agent=${agent:-}; agent=${agent%$'\r'}
  case "$dir" in ''|'#'*) continue;; esac
  listed=$((listed+1))
  name="${q}_${c}_r${r}_a${att}"
  [ -f "$dir/main.jsonl" ] || { echo "$name MISSING session record"; rc=5; continue; }
  extra=()
  [ -f "$dir/status.txt" ] && extra+=(--status-file "$dir/status.txt")
  [ -f "$dir/report.md" ] && extra+=(--report-file "$dir/report.md")
  if [ $# -eq 3 ]; then
    inp="$3/${q/-/}_input.json"
    [ -f "$inp" ] || { echo "$name MISSING input file"; rc=5; continue; }
    extra+=(--input-file "$inp")
  fi
  if [ -n "$replay" ]; then
    [ -f "$replay" ] || { echo "$name MISSING replay file"; rc=5; continue; }
    extra+=(--replay-file "$replay")
  fi
  [ -n "$agent" ] && extra+=(--replay-agent "$agent")
  if python -I "$here/eval_collect.py" "$dir" "$2" --by-run --question "$q" --condition "$c" --repeat "$r" --attempt "$att" ${extra[@]+"${extra[@]}"} </dev/null
  then done_n=$((done_n+1)); else echo "$name FAILED"; [ $rc -eq 0 ] && rc=1; fi
done < "$1"
[ "$listed" -gt 0 ] || { echo "the list names no run" >&2; exit 4; }
echo "$done_n of $listed runs collected"
exit $rc
