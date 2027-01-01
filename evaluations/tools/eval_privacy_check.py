#!/usr/bin/env python3
"""Check collected run folders before publishing.

usage: python -I eval_privacy_check.py <collected folder> [<sessions folder>]

Looks in every output file for file-system paths, local URLs, e-mail addresses,
UUIDs, the account names of this machine (read at run time), connector ids, and -
when the raw sessions are given - any sentence of 25+ characters from the server's
instruction text. Prints file, rule and count (never the matched text); exit code 1 if anything is found,
2 if there is nothing to check (no folder, no file, or no raw session where one was named).
"""
import glob
import json
import os
import re
import sys

UUID = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
RULES = {
    'uuid': re.compile(UUID),
    'email': re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}'),
    'windows path': re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]+[A-Za-z0-9_.]'),
    'unix path': re.compile(r'(?<![\w.:/])/(?:c|home|Users|tmp|var|root|opt|mnt|private|usr|etc|srv|app|data)/\w'),
    'app data folder': re.compile(r'AppData|\.claude[\\/]|scratchpad|scratch-workspaces', re.I),
    'local url': re.compile(r'file:/|https?://(?:localhost|127\.0\.0\.1|\[::1\])', re.I),
    'connector id': re.compile(r'mcp__(?!hypertriz__|other__)\w'),
    'desktop session id': re.compile(r'local_[0-9a-f]{8}|toolu_\w{10}|msg_\w{15}|agent-a[0-9a-f]{12}'),
}
names = {os.path.basename(os.path.expanduser('~')), os.environ.get('USERNAME', ''), os.environ.get('USER', '')}
tokens = sorted({t for n in names for t in [n] + n.split() if len(t) >= 4})
if tokens:
    RULES['account name'] = re.compile(r'(?<![A-Za-z])(?:' + '|'.join(map(re.escape, tokens)) + r')(?![A-Za-z])', re.I)


def squash(s):
    return re.sub(r'\s+', ' ', s).strip()


def prompt_sentences(root):
    """Sentences of the instruction sections of every triz_* result."""
    found = set()
    for p in glob.glob(os.path.join(glob.escape(root), '**', '*.jsonl'), recursive=True):
        calls = set()
        for line in open(p, encoding='utf-8', errors='replace'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            c = (r.get('message') or {}).get('content')
            if r.get('type') not in ('assistant', 'user') or not isinstance(c, list):
                continue
            for b in c:
                if b.get('type') == 'tool_use' and re.search(r'__triz_(next|solve|submit)$', b.get('name') or ''):
                    calls.add(b['id'])
                elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls:
                    t = b.get('content')
                    t = '\n'.join(x.get('text', '') for x in t if isinstance(x, dict)) if isinstance(t, list) else t or ''
                    for sec in re.split(r'(?m)^(?=#{1,2} )', t):
                        if re.match(r'## 주문 ', sec):
                            continue  # order material: the question and earlier answers
                        for ln in sec.split('\n'):
                            for sent in re.split(r'(?<=[.!?])\s+', ln):
                                sent = squash(sent).lstrip('-* ')
                                if len(sent) >= 25:
                                    found.add(sent)
    return found


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = sys.argv[1]
    if len(sys.argv) > 2 and not glob.glob(os.path.join(glob.escape(sys.argv[2]), '**', '*.jsonl'), recursive=True):
        print('NOTHING CHECKED: no session record in the sessions folder')
        return 2
    sents = prompt_sentences(sys.argv[2]) if len(sys.argv) > 2 else set()
    files = [p for p in glob.glob(os.path.join(glob.escape(root), '**', '*'), recursive=True) if os.path.isfile(p)]
    if not files:
        print('NOTHING CHECKED: no file in the target folder')
        return 2
    if len(sys.argv) > 2 and not sents:
        print('NOTHING CHECKED: no server sentence found in the sessions folder')
        return 2
    bad = 0
    for p in files:
        raw = open(p, encoding='utf-8', errors='replace').read()
        text = os.path.relpath(p, root) + '\n' + raw.replace('\\\\', '\\')
        for name, rx in RULES.items():
            n = len(rx.findall(text))
            if n:
                bad += 1
                print('FOUND %s x%d in %s' % (name, n, os.path.relpath(p, root)))
        flat = squash(raw.replace('\\"', '"').replace('\\n', ' '))
        n = sum(s in flat for s in sents)
        if n:
            bad += 1
            print('FOUND server sentence x%d in %s' % (n, os.path.relpath(p, root)))
    print('%d files checked, %d rules, %d server sentences compared, %d findings' % (len(files), len(RULES), len(sents), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
