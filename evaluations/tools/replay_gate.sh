#!/usr/bin/env bash
# Gate after the replay worker: checks that every replayed answer equals the source run's answer.
# usage: replay_gate.sh <replay agent name> <question, e.g. Q-001> <condition A|B|C|D> <repeat or -> <replay json, relative to the scratch root>
# Prints one line starting with "GATE PASS" or "GATE FAIL". On PASS the run is added to the registry.
S="${EVAL_SCRATCH:?set EVAL_SCRATCH to the folder that holds tools/ and eval/}"
R="${EVAL_ROOT:?set EVAL_ROOT to the working folder of the leading sessions}"
P="${EVAL_PROJECT_DIR:?set EVAL_PROJECT_DIR to the folder that holds the session records}"
agent="$1"; q="$2"; cond="$3"; rep="$4"; replay="$5"
[ -z "$replay" ] && { echo "GATE FAIL usage"; exit 0; }
export EVAL_SESSIONS="$S/eval/sessions"
sid=""
cd "$P" || { echo "GATE FAIL no project folder"; exit 0; }
for f in $(ls -t *.jsonl | head -40); do
  [ -n "${EVAL_SKIP_SESSION:-}" ] && [ "$f" = "$EVAL_SKIP_SESSION.jsonl" ] && continue
  if head -c 80000 "$f" | grep -q -F -- "반드시 \`$agent\`"; then sid="${f%.jsonl}"; break; fi
done
cd "$R"
[ -z "$sid" ] && { echo "GATE FAIL session record not found"; exit 0; }
name="g_${agent#triz-replay-}"
case "$name" in g_[a-z0-9-]*) rm -rf "$S/eval/sessions/$name" "$S/eval/collected2/_gate/$name";; *) echo "GATE FAIL bad name"; exit 0;; esac
bash "$S/tools/eval_snapshot.sh" "$name" "$sid" >/dev/null 2>&1 || { echo "GATE FAIL snapshot"; exit 0; }
out="$S/eval/collected2/_gate/$name"
args=(--question "$q" --condition "$cond" --replay-file "$R/$replay")
[ "$rep" != "-" ] && args+=(--repeat "$rep")
python -I "$S/tools/eval_collect.py" "$S/eval/sessions/$name" "$out" "${args[@]}" >/dev/null 2>&1
python -I - "$out/compliance.json" <<'PY'
import json, sys
try:
    c = json.load(open(sys.argv[1], encoding='utf-8')).get('replay') or {}
except Exception as e:
    print('GATE FAIL no compliance record'); sys.exit(0)
n, m = c.get('identical'), c.get('compared')
exp = len(c.get('entries') or [])
bad = [e.get('label') for e in (c.get('entries') or []) if not e.get('identical')]
if m and n == m and m == exp:
    print('GATE PASS %d/%d' % (n, m))
else:
    print('GATE FAIL %s/%s identical, differing: %s' % (n, m, ' '.join(map(str, bad))))
PY
res=$(python -I -c "
import json,sys
c=json.load(open(sys.argv[1],encoding='utf-8')).get('replay') or {}
print('ok' if c.get('compared') and c.get('identical')==c.get('compared')==len(c.get('entries') or []) else 'no')" "$out/compliance.json" 2>/dev/null)
if [ "$res" = "ok" ]; then
  r=""; [ "$rep" != "-" ] && r="$rep"
  grep -q "|$sid|" "$S/eval/registry.txt" || echo "$name|$sid|$q|$cond|$r|$replay" >> "$S/eval/registry.txt"
fi
