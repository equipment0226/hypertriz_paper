#!/usr/bin/env bash
# usage: eval_snapshot.sh <name> <session id>
# Copies one leading session transcript and its helper transcripts into
# <destination>/<name>/main.jsonl and <destination>/<name>/subagents/.
# Destination: $EVAL_SESSIONS, or eval/sessions next to the tools folder.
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
cp "$src/$sid.jsonl" "$dest/main.jsonl"
n=0
for f in "$src/$sid"/subagents/agent-*.jsonl; do
  [ -f "$f" ] || continue
  cp "$f" "$dest/subagents/"
  if [ -f "${f%.jsonl}.meta.json" ]; then cp "${f%.jsonl}.meta.json" "$dest/subagents/"; fi
  n=$((n+1))
done
echo "$name: main and $n helper transcripts copied"
