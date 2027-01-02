#!/usr/bin/env bash
# Everything after a run moved on: snapshot, collect, eligibility, judging inputs.
# usage: ab_update.sh <scratch folder> <folder the replay lists' paths start from> [<attempt name pattern>]
#   The pattern (extended regular expression) limits snapshot and collection, e.g. 'q003|q013'.
#   ONLY=table skips snapshot and collection; NO_BUILD=1 stops after the eligibility table.
# A new attempt needs its line in ab_attempts.tsv (beside this script) and its session id in
# eval/registry.txt or eval/registry_excluded.txt first.
# Exit code: the first step that failed (a listed attempt without a record gives 5, and the later
# steps still run with what is there).
set -u
[ $# -ge 2 ] || { sed -n '2,9p' "$0" >&2; exit 2; }
S=$1; R=$2; pat=${3:-.}
here=$(cd "$(dirname "$0")" && pwd); command -v cygpath >/dev/null 2>&1 && here=$(cygpath -m "$here")
export EVAL_SESSIONS="$S/eval/sessions"
rc=0; keep() { [ "$1" -eq 0 ] || [ $rc -ne 0 ] || rc=$1; }
if [ "${ONLY:-}" != table ]; then
  list=$(mktemp)
  python -I "$here/eval_eligibility.py" list "$here/ab_attempts.tsv" "$S/eval/sessions" "$R" | tr -d '\r' | grep -E "sessions/[^|]*($pat)" > "$list"
  while IFS='|' read -r dir _; do
    name=${dir##*/}
    sid=$(cat "$S/eval/registry.txt" "$S/eval/registry_excluded.txt" 2>/dev/null | tr -d '\r' | awk -F'|' -v n="$name" '$1==n{print $2; exit}')
    [ -z "$sid" ] || bash "$here/eval_snapshot.sh" "$name" "$sid" </dev/null 2>&1 | sed 's/[0-9a-f]\{8\}-[0-9a-f-]\{27\}/<session>/g'
  done < "$list"
  bash "$here/eval_collect_all.sh" "$list" "$S/eval/collected3" "$S/eval"; keep $?
  rm -f "$list"
fi
python -I "$here/eval_eligibility.py" table "$here/ab_attempts.tsv" "$S/eval/collected3" "$R" "$here/judge/exclusions.json" "$R/.claude/agents" "$S/eval/judging_v2/baseline" "$S/eval/eligibility"; keep $?
[ -n "${NO_BUILD:-}" ] || for f in "$S"/eval/judging_v2/settings*.json; do  # one folder of batches per settings file
  python -I "$here/judge/build_all.py" "$f"; keep $?
done
exit $rc
