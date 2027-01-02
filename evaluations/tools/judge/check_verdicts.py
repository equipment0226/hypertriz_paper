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


def read_reply(path, batch, keys):
    """(reply, '') when the file counts, (None, why) otherwise. A file counts as a whole: its batch id
    is the task's, and every item of the task is answered once and nothing else, on the scale
    (judging) or in one group (grouping)."""
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        d = parse_reply(f.read())
    if d is None:
        return None, 'not readable as JSON'
    if d.get('batch') != batch:
        return None, 'batch id in the reply differs'
    field = 'groups' if batch.startswith('P') else 'verdicts'
    items = d.get(field)
    if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
        return None, 'no list of ' + field
    if field == 'groups':
        if any(not isinstance(g.get('keys'), list) or not g['keys'] for g in items):
            return None, 'a group without keys'
        got = [k for g in items for k in g['keys']]
    else:
        if any(type(v.get(c)) is not int or v[c] not in ok for v in items for c, ok in ALLOWED.items()):
            return None, 'value missing or outside the scale'
        got = [v.get('key') for v in items]
    if sorted(map(str, got)) != sorted(keys):
        return None, 'keys differ from the batch: %d missing, %d unknown, %d twice' % (
            len(set(keys) - set(map(str, got))), len(set(map(str, got)) - set(keys)), len(got) - len(set(map(str, got))))
    return d, ''


def retry_name(reply):
    return re.sub(r'\.json$', '.retry1.json', reply)


def accepted(batch, keys, reply):
    """(reply, file, problems): the file that counts for one task. The original if it is valid; the
    retry only when the original is there and invalid. Used by the completeness check, by the merge
    and by the analysis, so that all three take the same file."""
    if not os.path.exists(reply):
        return None, None, [(os.path.basename(reply), 'no reply')] + (
            [(os.path.basename(retry_name(reply)), 'retry without an original, not used')] if os.path.exists(retry_name(reply)) else [])
    problems = []
    for p in (reply, retry_name(reply)):
        if os.path.exists(p):
            d, why = read_reply(p, batch, keys)
            if d is not None:
                return d, p, problems
            problems.append((os.path.basename(p), why))
    return None, None, problems


def state(batch, batch_file, reply):
    """('done' | 'open' | 'given up', file to write next)"""
    with open(batch_file, encoding='utf-8') as f:
        keys = re.findall(r'^### (K\d+)\s*$', f.read(), re.M)
    d, p, _ = accepted(batch, keys, reply)
    if d is not None:
        return 'done', p
    if not os.path.exists(reply):
        return 'open', reply
    return ('given up' if os.path.exists(retry_name(reply)) else 'open'), retry_name(reply)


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
