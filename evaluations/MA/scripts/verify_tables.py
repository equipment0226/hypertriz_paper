"""Recount results/regular20/precision.csv from the judges' answer files by another route than merge_verdicts.py and analyze.py.
usage: python -I verify_tables.py <evaluations/MA>
Reads verdicts/, key_map.jsonl, sample_ids.csv. Covers every outcome that needs no system decision (all but lane and level).
Majority of the used answers; two that differ or fewer than two: undecided. An outcome of several criteria is 0 when one is 0.
"""
import collections
import csv
import glob
import json
import math
import os
import sys
root = sys.argv[1]
OUT = {  # outcome: [(criterion, lowest value that counts)]
    'faithful': ['faithful'], 'distinct': ['distinct'], 'goal kept': ['goal_kept'], 'fixed conditions kept': ['fixed_kept'], 'nothing added': ['no_added'], 'all harms covered': [('coverage', 2)],
    'coherent and relevant': ['region', 'relevant'], 'coherent region': ['region'], 'relevant': ['relevant'], 'grounded': ['grounded'], 'ideal fits problem': ['ideal_ok'], 'both': ['grounded', 'ideal_ok'],
    'same solution': [('same', 2)], 'same or overlapping': ['same'], 'relevant and transfer sound': ['relevant', 'transfer_ok'], 'transfer sound': ['transfer_ok'], 'really another field': ['cross_field'],
    'relevant and used consistently': ['relevant', 'consistent'], 'a general effect, not a design step': ['is_effect'], 'used consistently': ['consistent'], 'principle stated correctly': ['principle_ok'],
    'useful (G1 C1 M2)': ['G', 'C', ('M', 2)], 'goal': ['G'], 'conditions': ['C'], 'mechanism sound': [('M', 2)]}
ALL3 = {'case': ['relevant', 'transfer_ok', 'cross_field'], 'effect': ['relevant', 'consistent', 'principle_ok']}
SKIP = ('R1-MA-05-042', 'R2-MA-05-053', 'R3-MA-05-010')
ans = {}
for p in glob.glob(os.path.join(glob.escape(root), 'verdicts', 'round*', '*.json')):
    a = json.load(open(p, encoding='utf-8-sig'))
    if a['batch_id'] not in SKIP:
        ans.update({(a['batch_id'], v['key']): v for v in a['verdicts']})
votes = collections.defaultdict(list)
for k in map(json.loads, open(os.path.join(root, 'key_map.jsonl'), encoding='utf-8')):
    if (k['batch_id'], k['key']) in ans:
        votes[k['id']].append(ans[(k['batch_id'], k['key'])])


def label(id_, c):
    vs = sorted(v[c] for v in votes[id_])
    return vs[1] if len(vs) == 3 else vs[0] if len(vs) == 2 and vs[0] == vs[1] else None  # with three votes the median is the majority, or the middle of 0 1 2


def outcome(id_, tests):
    xs = [label(id_, t[0]) for t in tests]
    xs = [None if x is None else int(x >= t[1]) for x, t in zip(xs, tests)]
    return 0 if 0 in xs else None if None in xs else 1


ids = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(root, 'sample_ids.csv'), encoding='utf-8-sig')):
    if r['group'] == 'regular':
        ids[r['kind']].append(r['id'])
n = bad = skipped = 0
for r in csv.DictReader(open(os.path.join(root, 'results', 'regular20', 'precision.csv'), encoding='utf-8-sig')):
    name, flip = r['outcome'], False
    if name in ('different', 'different or overlapping'):
        name, flip = {'different': 'same or overlapping', 'different or overlapping': 'same solution'}[name], True
    tests = ALL3[r['kind']] if name == 'all three' else OUT.get(name)
    if tests is None:
        skipped += 1
        continue
    xs = [outcome(i, [t if isinstance(t, tuple) else (t, 1) for t in tests]) for i in ids[r['kind']]]
    xs = [1 - x if flip else x for x in xs if x is not None]
    k, m, z = sum(xs), len(xs), 1.959963984540054
    mid, half = (k + z * z / 2) / (m + z * z), z * math.sqrt(k * (m - k) / m + z * z / 4) / (m + z * z)
    want = (k, m, k / m, mid - half, mid + half)
    have = (int(r['yes']), int(r['n']), float(r['precision_pct']) / 100, float(r['wilson_low']) / 100, float(r['wilson_high']) / 100)
    n += 1
    if want[:2] != have[:2] or any(abs(a - b) > .000501 for a, b in zip(want[2:], have[2:])):
        bad += 1
        print('DIFFERENT', r['kind'], r['outcome'], want, have)
print('outcomes compared %d, different %d, not covered (lane, level) %d' % (n, bad, skipped))
sys.exit(1 if bad else 0)
