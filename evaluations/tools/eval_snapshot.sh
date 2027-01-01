#!/usr/bin/env bash
# usage: eval_snapshot.sh <name> <session id>
# Copies one leading session transcript and its helper transcripts into
# <destination>/<name>/main.jsonl and <destination>/<name>/subagents/.
# Destination: $EVAL_SESSIONS, or eval/sessions next to the tools folder.
# A file is copied again only when its size differs or the original is newer.
# The copies are raw transcripts: keep them local, never commit them.
set -eu
[ $# -eq 2 ] || { echo "usage: $0 <name> <session id>" >&2; exit 2; }
name=$1; sid=$2
case "$name$sid" in *[!A-Za-z0-9_-]*) echo "bad name or session id" >&2; exit 2;; esac
here=$(cd "$(dirname "$0")" && pwd)
dest="${EVAL_SESSIONS:-$here/../eval/sessions}/$name"
src=""
for d in "$HOME"/.claude/projects/*; do
  if [ -f "$d/$sid.jsonl" ]; then src=$d; break; fi
done
[ -n "$src" ] || { echo "session not found: $name" >&2; exit 1; }
mkdir -p "$dest/subagents"
command -v cygpath >/dev/null 2>&1 && { src=$(cygpath -m "$src"); dest=$(cygpath -m "$dest"); }
python -I - "$src" "$sid" "$dest" "$name" <<'PY'
import os, shutil, sys
src, sid, dest, name = sys.argv[1:]
if os.name == 'nt':  # paths longer than 260 characters
    src, dest = ('\\\\?\\' + os.path.abspath(x) for x in (src, dest))


def copy(a, b):
    x = os.stat(a)
    if not os.path.exists(b) or os.stat(b).st_size != x.st_size or x.st_mtime > os.stat(b).st_mtime:
        shutil.copyfile(a, b)


copy(os.path.join(src, sid + '.jsonl'), os.path.join(dest, 'main.jsonl'))
n = 0
helpers = os.path.join(src, sid, 'subagents')
for f in sorted(os.listdir(helpers)) if os.path.isdir(helpers) else []:
    if f.startswith('agent-') and f.endswith(('.jsonl', '.meta.json')):
        copy(os.path.join(helpers, f), os.path.join(dest, 'subagents', f))
        n += f.endswith('.jsonl')
print('%s: main and %d helper transcripts copied' % (name, n))
PY
