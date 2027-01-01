"""Seeded subset of 30 items per module for a human to label. No system decision is shown.
usage: python -I make_label_sheets.py <sample.jsonl> <contexts.json> <out dir>
Writes <out>/label_MA-0X.csv (send to the labeller) and <out>/label_map.csv (label id -> item, keep apart).
Only the 20 regular runs; kinds of a module get equal shares, questions are drawn in turn.
"""
import collections
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

N = 30
sample, ctx, out = C.read_jsonl(sys.argv[1]), json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3]
flat = lambda v, pad='': '\n'.join('%s%s: %s' % (pad, k, '\n' + flat(x, pad + '  ') if isinstance(x, dict) else ' / '.join(x) if isinstance(x, list) else x) for k, x in v.items())
mapping = []
for mod in sorted({x['module'] for x in sample}):
    kinds = collections.defaultdict(list)
    for x in sample:
        if x['module'] == mod and x['group'] == 'regular':
            kinds[x['kind']].append(x)
    queues = []
    for k, xs in sorted(kinds.items()):
        r, by = C.rng('label', mod, k), collections.defaultdict(list)
        for x in sorted(xs, key=lambda x: x['id']):
            by[x['q']].append(x)
        for v in by.values():
            r.shuffle(v)
        qs, line = sorted(by), []
        r.shuffle(qs)
        while any(by.values()):
            line += [by[q].pop() for q in qs if by[q]]
        queues.append(line)
    picked = []
    while len(picked) < N and any(queues):
        picked += [q.pop(0) for q in queues if q]
    picked = picked[:N]
    C.rng('label-order', mod).shuffle(picked)
    crit = list(dict.fromkeys(c for x in picked for c in C.criteria_of(x)))
    rows = []
    for i, x in enumerate(picked, 1):
        lid = 'H%s-%02d' % (mod[-2:], i)
        own = C.criteria_of(x)
        rows.append({'label_id': lid, 'item_type': x['type'], 'question': ctx[x['q']]['question'], 'fixed_conditions': ctx[x['q']]['fixed'], 'item': flat(x['payload']),
                     **{c: '' if c in own else '해당 없음' for c in crit}, 'note': ''})
        mapping.append({'label_id': lid, 'id': x['id']})
    C.write_csv(os.path.join(out, 'label_%s.csv' % mod), rows)
    print(mod, len(rows), dict(collections.Counter(x['kind'] for x in picked)))
C.write_csv(os.path.join(out, 'label_map.csv'), mapping)
