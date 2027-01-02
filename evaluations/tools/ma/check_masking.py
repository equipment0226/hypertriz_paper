"""Can the system's merge decision be read from the form of the texts in a set of pair batches? Reads the batch files a judge sees.
usage: python -I check_masking.py <judging dir> <sample.jsonl> <out.csv> [--round N]
Two tests on one round of the 20 regular questions (key_map is used only to score):
1. the line-break rule: a break inside the first 650 characters of b means 'not merged';
2. a logistic rule on form alone, trained on the other questions and scored on the questions left out (ten folds of questions): lengths only, and lengths plus
   counts of digits, brackets, operators, commas, Latin letters and verb endings. Meaning and likeness of the two texts are not used.
3. rule 2 again on the pairs marked whole_names by mask_pairs.py (both names whole, 30 characters or more), when there are any.
Compared with always naming the larger class, and with the range of the AUC when the labels are shuffled inside each question (1,000 times, 95%).
"""
import collections
import math
import os
import re
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

jd, sample_path, out = sys.argv[1:4]
rnd = int(sys.argv[sys.argv.index('--round') + 1]) if '--round' in sys.argv else 1
C.load_manifest(jd)
items = {x['id']: x for x in C.read_jsonl(sample_path) if x['type'] == 'solution_pair' and x['group'] == 'regular'}
where = {(k['batch_id'], k['key']): k['id'] for k in C.read_jsonl(os.path.join(jd, 'key_map.jsonl')) if k['round'] == rnd and k['id'] in items}
rows = []
for bid in sorted({b for b, _ in where}):
    text = open(os.path.join(jd, 'batches', 'round%d' % rnd, bid + '.md'), encoding='utf-8').read().split('\n# 항목\n', 1)[1]
    for block in re.split(r'(?m)^### ', text)[1:]:
        key, rest = block.split('\n', 1)
        if (bid, key) not in where:
            continue
        m = re.search(r'(?ms)^- a: (.*?)\n- b: (.*)\Z', re.sub(r'\n+# 묶음 끝.*', '', rest, flags=re.S).strip())
        it = items[where[(bid, key)]]
        rows.append((it['q'], int(it['kind'] in ('other_version', 'also_covers')), m.group(1), m.group(2), it['meta'].get('whole_names')))
y = [r[1] for r in rows]


def features(a, b, more):
    la, lb = len(a), len(b)
    f = [min(la, lb), max(la, lb), abs(la - lb)]
    if more:
        for p in (r'\d', r'[()]', r'[·+/→]', r',', r'[A-Za-z]'):
            x, z = (len(re.findall(p, s)) for s in (a, b))
            f += [x + z, abs(x - z)]
        f.append(sum(bool(re.search(r'다[.]?$', s)) for s in (a, b)))
    return f


def solve(A, v):
    n = len(v)
    M = [r[:] + [x] for r, x in zip(A, v)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i and M[r][i]:
                k = M[r][i] / M[i][i]
                M[r] = [x - k * z for x, z in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def held_out(F):
    """Newton steps of a ridge logistic regression (penalty 1)."""
    qs = sorted({r[0] for r in rows})
    s = [0.] * len(F)
    for fold in (set(qs[i::10]) for i in range(10)):
        tr = [i for i, r in enumerate(rows) if r[0] not in fold]
        m = len(F[0])
        mu = [sum(F[i][k] for i in tr) / len(tr) for k in range(m)]
        sd = [math.sqrt(sum((F[i][k] - mu[k]) ** 2 for i in tr) / len(tr)) or 1 for k in range(m)]
        X = [[1.] + [(f[k] - mu[k]) / sd[k] for k in range(m)] for f in F]
        w = [0.] * (m + 1)
        for _ in range(8):
            H = [[float(i == j) for j in range(m + 1)] for i in range(m + 1)]
            g = w[:]
            for i in tr:
                x = X[i]
                p = 1 / (1 + math.exp(-max(-30, min(30, sum(a * b for a, b in zip(w, x))))))
                v = p * (1 - p)
                for a in range(m + 1):
                    g[a] += (p - y[i]) * x[a]
                    va = v * x[a]
                    for b in range(m + 1):
                        H[a][b] += va * x[b]
            w = [a - b for a, b in zip(w, solve(H, g))]
        for i, r in enumerate(rows):
            if r[0] in fold:
                s[i] = sum(a * b for a, b in zip(w, X[i]))
    return s


def ranks(s):
    o, r, i = sorted(range(len(s)), key=lambda i: s[i]), [0.] * len(s), 0
    while i < len(o):
        j = i
        while j < len(o) and s[o[j]] == s[o[i]]:
            j += 1
        for k in range(i, j):
            r[o[k]] = (i + j + 1) / 2
        i = j
    return r




def auc(r, lab):
    P, N = sum(lab), len(lab)
    return (sum(x for x, t in zip(r, lab) if t) - P * (P + 1) / 2) / (P * (N - P))


P, N = sum(y), len(y)
larger = max(P, N - P) / N
table = [{'rule': 'always the larger class', 'pairs': N, 'accuracy': round(larger, 3), 'auc': .5}]
lb = [int('\n' not in r[3][:650]) for r in rows]
table.append({'rule': 'line break in b', 'pairs': N, 'accuracy': round(sum(a == b for a, b in zip(lb, y)) / N, 3), 'auc': round(auc(ranks(lb), y), 3)})
tests = [(rows, 'lengths, other questions', False), (rows, 'lengths and surface marks, other questions', True)]
part = [r for r in rows if r[4] == 'yes']
if part:
    tests += [(part, 'whole names of 30 characters or more: ' + n, m) for _, n, m in tests]
for rows, name, more in tests:
    y, N, by = [r[1] for r in rows], len(rows), collections.defaultdict(list)
    for i, r in enumerate(rows):
        by[r[0]].append(i)
    s = held_out([features(r[2], r[3], more) for r in rows])
    r, g, null = ranks(s), C.rng('mask-null', name), []
    for _ in range(1000):
        lab = y[:]
        for ix in by.values():
            v = [y[i] for i in ix]
            g.shuffle(v)
            for i, t in zip(ix, v):
                lab[i] = t
        null.append(auc(r, lab))
    null.sort()
    table.append({'rule': name, 'pairs': N, 'accuracy': round(sum((a > 0) == bool(t) for a, t in zip(s, y)) / N, 3), 'auc': round(auc(r, y), 3), 'larger_class': round(max(sum(y), N - sum(y)) / N, 3),
                  'auc_shuffled_low': round(C.percentile(null, .025), 3), 'auc_shuffled_high': round(C.percentile(null, .975), 3)})
C.write_csv(out, table, ['rule', 'pairs', 'larger_class', 'accuracy', 'auc', 'auc_shuffled_low', 'auc_shuffled_high'])
for t in table:
    print(t)
