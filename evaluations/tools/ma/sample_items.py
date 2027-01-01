"""Seeded sample, stratified by question.
usage: python -I sample_items.py <items dir> <out dir> [--stage <stage jsonl>]
Writes <out>/sample.jsonl, <out>/sample_ids.csv and <out>/sampling_table.csv (frame size, sample size, expected 95% Wilson half-widths).
"""
import collections
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

args = sys.argv[1:]
stage = args[args.index('--stage') + 1] if '--stage' in args else None
plan = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sampling_plan.json'), encoding='utf-8'))
items = C.load_items(args[0])
for it in items:
    it['group'] = 'exception' if it['q'] == C.EXCEPTION else 'regular'
if stage:
    for it in C.read_jsonl(stage):
        items.append({**it, 'group': 'stage'})


def allocate(sizes, target):
    """Equal shares; the share a small question cannot use is spread over the rest. Remainders go in seeded order."""
    give = dict.fromkeys(sizes, 0)
    left = min(target, sum(sizes.values()))
    while left:
        room = [q for q in sizes if give[q] < sizes[q]]
        share = left // len(room)
        if not share:
            for q in sorted(room, key=lambda q: C.rng('remainder', target, q).random())[:left]:
                give[q] += 1
            break
        for q in room:
            x = min(share, sizes[q] - give[q])
            give[q] += x
            left -= x
    return give


strata = collections.defaultdict(lambda: collections.defaultdict(list))
for it in items:
    strata[(it['module'], it['group'], it['type'], it['kind'])][it['q']].append(it)
sample, table = [], []
for (mod, group, type_, kind), by_q in sorted(strata.items()):
    target = plan[group][kind]
    frame = sum(map(len, by_q.values()))
    give = allocate({q: len(v) for q, v in by_q.items()}, frame if target == 'all' else target)
    for q, v in sorted(by_q.items()):
        v.sort(key=lambda x: x['id'])
        for it in C.rng('sample', group, type_, kind, q).sample(v, give[q]):
            sample.append({**it, 'frame_q': len(v), 'sample_q': give[q]})
    n = sum(give.values())
    half = lambda p: round((lambda w: (w[1] - w[0]) / 2 * 100)(C.wilson(p * n, n)), 1) if n else ''
    table.append({'module': mod, 'group': group, 'type': type_, 'kind': kind, 'questions': sum(x > 0 for x in give.values()), 'frame': frame, 'n': n,
                  'taken': 'all' if n == frame else 'sample', 'min_per_question': min(give.values()), 'max_per_question': max(give.values()),
                  'half_width_pp_p50': half(.5), 'half_width_pp_p80': half(.8), 'half_width_pp_p90': half(.9)})
C.write_jsonl(os.path.join(args[1], 'sample.jsonl'), sample)
C.write_csv(os.path.join(args[1], 'sampling_table.csv'), table)
C.write_csv(os.path.join(args[1], 'sample_ids.csv'), sample, ['id', 'module', 'type', 'kind', 'group', 'q', 'frame_q', 'sample_q'])
for t in table:
    print(t['module'], t['group'], t['kind'], '%s/%s' % (t['n'], t['frame']), 'half-width pp', t['half_width_pp_p50'], t['half_width_pp_p80'])
