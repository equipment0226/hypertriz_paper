#!/usr/bin/env bash
# Gate after the replay worker. Prints one line starting with "GATE PASS" or "GATE FAIL".
# usage: replay_gate.sh <replay agent name> <question> <condition A|B|C|D> <repeat or -> <replay json, relative to the working folder> <run id>
# Exit codes: 0 pass, 1 a check failed, 2 wrong call or missing file, 3 session record not found or not unique.
# Folders come from GATE_SCRATCH, GATE_WORK and GATE_PROJECT (see replay_gate.py).
here=$(cd "$(dirname "$0")" && pwd)
command -v cygpath >/dev/null 2>&1 && here=$(cygpath -m "$here")
exec python -I "$here/replay_gate.py" "$@"
