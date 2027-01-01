"""Which tasks of a list still need a reply. Needs no other file; shows no batch content.

usage: python -I check_verdicts.py <tasks.tsv>

Columns of the list: batch id, batch file, reply file. Prints one line per open task (id, batch
file, file to write), then the counts. A reply that is there but not valid is asked for once
more, in <reply>.retry1.json; after that the batch is listed as given up.
"""
import json
import os
import re
import sys

ALLOWED = {'G': (0, 1), 'C': (0, 1), 'M': (0, 1, 2)}


def parse_reply(text):
    """The JSON object in a reply: as is, inside a code fence, or between the outer braces."""
    t = text.strip().lstrip('\ufeff')
    tries = [t] + re.findall(r'```(?:json)?\s*\n(.*?)```', t, re.S)
    if '{' in t and '}' in t:
        tries.append(t[t.index('{'):t.rindex('}') + 1])
    for x in tries:
        try:
            v = json.loads(x)
        except ValueError:
            continue
        if isinstance(v, dict):
            return v
    return None


def valid(path, batch, keys):
    """Every item of the batch answered once, on the scale (or placed in one group)."""
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        d = parse_reply(f.read())
    if d is None or d.get('batch') != batch:
        return False
    if batch.startswith('P'):
        got = [k for g in d.get('groups') or [] if isinstance(g, dict) for k in g.get('keys') or []]
    else:
        vs = [v for v in d.get('verdicts') or [] if isinstance(v, dict)]
        if any(type(v.get(c)) is not int or v[c] not in ok for v in vs for c, ok in ALLOWED.items()):
            return False
        got = [v.get('key') for v in vs]
    return sorted(map(str, got)) == sorted(keys)


def state(batch, batch_file, reply):
    """('done' | 'open' | 'given up', file to write next)"""
    with open(batch_file, encoding='utf-8') as f:
        keys = re.findall(r'^### (K\d+)\s*$', f.read(), re.M)
    retry = re.sub(r'\.json$', '.retry1.json', reply)
    for p in (reply, retry):
        if not os.path.exists(p):
            return 'open', p
        if valid(p, batch, keys):
            return 'done', p
    return 'given up', retry


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding='utf-8') as f:
        rows = [x.rstrip('\n').split('\t') for x in f if x.strip() and not x.startswith('batch')]
    n = {'done': 0, 'open': 0, 'given up': 0}
    for b, src, dst in rows:
        s, p = state(b, src, dst)
        n[s] += 1
        if s != 'done':
            print('\t'.join([s, b, src, p]))
    print('done %d, open %d, given up %d, all %d' % (n['done'], n['open'], n['given up'], len(rows)))


if __name__ == '__main__':
    main()
