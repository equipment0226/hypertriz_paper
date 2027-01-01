"""MA-04 (unmasked) beside MA-04b (masked), pair by pair, on the same 1,160 pairs of the 20 regular questions.
usage: python -I compare_ma04.py <evaluations/MA> <folder with key_map.jsonl and verdicts/> <out dir>
Recounts both from the judges' answer files (median of three votes = majority, or the middle value when all differ);
it does not use merge_verdicts.py or analyze.py. Interval of the difference: questions drawn again 10,000 times, seed 20270101, same draws for both.
"""
import collections
import csv
import glob
import json
import os
import random
import sys
ma, jd, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)


def labels(root):
    ans, votes = {}, collections.defaultdict(list)
    for p in glob.glob(os.path.join(glob.escape(root), 'verdicts', 'round*', '*.json')):
        a = json.load(open(p, encoding='utf-8-sig'))
        for v in a['verdicts']:
            ans[a['batch_id'], v['key']] = v
    for k in map(json.loads, open(os.path.join(root, 'key_map.jsonl'), encoding='utf-8')):
        if k['module'] in ('MA-04', 'MA-04b') and (k['batch_id'], k['key']) in ans:
            votes[k['id'].split('|', 1)[1]].append(int(ans[k['batch_id'], k['key']]['same']))
    return {i: sorted(v)[1] for i, v in votes.items() if len(v) == 3}


items = [r for r in csv.DictReader(open(os.path.join(ma, 'sample_ids.csv'), encoding='utf-8-sig')) if r['group'] == 'regular' and r['module'] == 'MA-04']
A, B = labels(ma), labels(jd)
questions = sorted({r['id'].split('|')[1] for r in items})
rng = random.Random(20270101)
draws = [collections.Counter(rng.choices(questions, k=len(questions))) for _ in range(10000)]
TESTS = {'same solution': lambda x: x == 2, 'same or overlapping': lambda x: x >= 1, 'different': lambda x: x == 0, 'different or overlapping': lambda x: x <= 1}


def ci(f):
    xs = sorted(x for x in map(f, draws) if x is not None)
    return [round(xs[int(len(xs) * .025)], 1), round(xs[min(len(xs) - 1, int(len(xs) * .975))], 1)]


rows, cross = [], []
for kind in ('other_version', 'nearest_neighbour', 'random_control', 'also_covers'):
    ids = [r['id'].split('|', 1)[1] for r in items if r['kind'] == kind]
    for a in (2, 1, 0):
        for b in (2, 1, 0):
            cross.append({'kind': kind, 'MA-04 verdict': a, 'MA-04b verdict': b, 'pairs': sum(A[i] == a and B[i] == b for i in ids)})
    for name, t in TESTS.items():
        n, x, y = collections.Counter(), collections.Counter(), collections.Counter()
        for i in ids:
            q = i.split('|')[0]
            n[q] += 1
            x[q] += t(A[i])
            y[q] += t(B[i])
        share = lambda c: lambda d: 100 * sum(c[q] * k for q, k in d.items()) / m if (m := sum(n[q] * k for q, k in d.items())) else None
        gap = lambda d: None if share(y)(d) is None else share(y)(d) - share(x)(d)
        one, N = collections.Counter(questions), len(ids)
        rows.append({'kind': kind, 'outcome': name, 'pairs': N, 'questions': len([q for q in n if n[q]]),
                     'MA-04_yes': sum(x.values()), 'MA-04_pct': round(share(x)(one), 1), 'MA-04b_yes': sum(y.values()), 'MA-04b_pct': round(share(y)(one), 1),
                     'difference_pp': round(gap(one), 1), 'difference_boot_low': ci(gap)[0], 'difference_boot_high': ci(gap)[1],
                     'same_verdict_in_both_pct': round(100 * sum(A[i] == B[i] for i in ids) / N, 1)})
for name, rs in (('comparison.csv', rows), ('comparison_cross.csv', cross)):
    with open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, list(rs[0]))
        w.writeheader()
        w.writerows(rs)
for r in rows:
    print(r)
print('pairs %d, with three votes in both %d' % (len(items), sum(r['id'].split('|', 1)[1] in A and r['id'].split('|', 1)[1] in B for r in items)))
