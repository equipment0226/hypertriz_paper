# summary_coverage.py <repository root> <out folder>
# For each regular question: how many author-adopted reference solutions are matched by the full list of reported
# candidates, by the candidates shown in the summary, and by as many candidates drawn at random without replacement.
# Reads <Q>/<Q>_ideas_evaluation.xlsx (sheets '전수 대조' and '최종 추천'); the pair labels are used as they are.
import collections
import csv
import glob
import io
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xlsx_min

ROOT, OUT = sys.argv[1], sys.argv[2]
SKIP = {'Q-018'}                      # not in the evaluation population
SEED, DRAWS = 20270101, 50000


def table(rows):
    head = [str(h or '').strip() for h in rows[0]]
    return [dict(zip(head, [('' if v is None else str(v).strip()) for v in r] + [''] * len(head))) for r in rows[1:] if any(r)]


os.makedirs(OUT, exist_ok=True)
per_q, labels, details = [], collections.Counter(), []
sim = {'strict': [0] * DRAWS, 'relaxed': [0] * DRAWS}
rng = random.Random(SEED)
for path in sorted(glob.glob(os.path.join(ROOT, 'Q-*', 'Q-*_ideas_evaluation.xlsx'))):
    q = os.path.basename(os.path.dirname(path))
    if q in SKIP:
        continue
    sh = xlsx_min.sheets(path)
    pairs, picks = table(sh['전수 대조']), [r['Child ID'] for r in table(sh['최종 추천']) if r['Child ID']]
    cands = sorted({r['Child ID'] for r in pairs})
    n, k = len(cands), len(picks)
    assert set(picks) <= set(cands) and len(set(picks)) == k, q
    labels.update(r['쌍 판정'] for r in pairs)
    match = {'strict': collections.defaultdict(set), 'relaxed': collections.defaultdict(set)}
    adopted, held = set(), collections.defaultdict(set)
    for r in pairs:
        if r['논문 상태'] != '채택':
            continue
        o = r['원안 번호']
        adopted.add(o)
        if r['쌍 판정'].startswith('핵심'):
            match['strict'][o].add(r['Child ID'])
        if r['쌍 판정'].startswith('핵심') or r['쌍 판정'].startswith('부분'):
            match['relaxed'][o].add(r['Child ID'])
        if r['쌍 판정'].startswith('보류'):
            held[o].add(r['Child ID'])
    row = {'question': q, 'candidates': n, 'summary': k, 'adopted': len(adopted)}
    for kind in ('strict', 'relaxed'):
        m = match[kind]
        row['full_' + kind] = sum(1 for o in adopted if m[o])
        row['summary_' + kind] = sum(1 for o in adopted if m[o] & set(picks))
        row['expected_' + kind] = sum(1 - math.comb(n - len(m[o]), k) / math.comb(n, k) for o in adopted)
    row['held_only'] = sum(1 for o in adopted if not match['relaxed'][o] and held[o])
    per_q.append(row)
    for o in sorted(adopted, key=lambda x: (len(x), x)):
        details.append({'question': q, 'original': o, 'strict_candidates': len(match['strict'][o]), 'relaxed_candidates': len(match['relaxed'][o]),
                        'strict_in_summary': int(bool(match['strict'][o] & set(picks))), 'relaxed_in_summary': int(bool(match['relaxed'][o] & set(picks))),
                        'held_pairs': len(held[o])})
    for i in range(DRAWS):
        s = set(rng.sample(cands, k))
        for kind in ('strict', 'relaxed'):
            sim[kind][i] += sum(1 for o in adopted if match[kind][o] & s)

tot = {'question': 'total'}
for c in per_q[0]:
    if c != 'question':
        tot[c] = sum(r[c] for r in per_q)
cols = list(per_q[0])
with io.open(os.path.join(OUT, 'summary_coverage_per_question.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in per_q + [tot]:
        w.writerow({c: ('%.4f' % v if isinstance(v, float) else v) for c, v in r.items()})
with io.open(os.path.join(OUT, 'summary_coverage_per_original.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(details[0]))
    w.writeheader()
    w.writerows(details)
q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))]
rows = [{'criterion': kind, 'adopted': tot['adopted'], 'full': tot['full_' + kind], 'summary': tot['summary_' + kind],
         'expected_random': '%.4f' % tot['expected_' + kind], 'random_2.5%': q(sim[kind], 0.025), 'random_97.5%': q(sim[kind], 0.975),
         'share_of_draws_at_or_above_summary': '%.4f' % (sum(x >= tot['summary_' + kind] for x in sim[kind]) / DRAWS)} for kind in ('strict', 'relaxed')]
with io.open(os.path.join(OUT, 'summary_coverage_totals.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print('questions %d, candidates %d, summary %d, adopted %d' % (len(per_q), tot['candidates'], tot['summary'], tot['adopted']))
for r in rows:
    print(r)
print('held only', tot['held_only'], [(r['question'], r['held_only']) for r in per_q if r['held_only']])
print('strict in summary', [(d['question'], d['original']) for d in details if d['strict_in_summary']])
print('questions without a strict match', sum(1 for r in per_q if not r['full_strict']), '; all adopted matched (relaxed)', sum(1 for r in per_q if r['full_relaxed'] == r['adopted']))
print('pairs', sum(labels.values()), dict(labels))
