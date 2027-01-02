"""Step 6a. Re-derive the pooled and per-question counts from doi_unique.csv alone and compare with summary.json.
Usage: python -I verify_tables.py <out_dir>"""
import sys, csv, json, os
D = sys.argv[1]; R = list(csv.DictReader(open(os.path.join(D, 'doi_unique.csv'), encoding='utf-8-sig'))); S = json.load(open(os.path.join(D, 'summary.json'), encoding='utf-8'))
O = list(csv.DictReader(open(os.path.join(D, 'doi_occurrences.csv'), encoding='utf-8-sig'))); bad = 0; n = 0
def w(k, n, z=1.959963984540054):
    a = k + z * z / 2; b = z * (k * (n - k) / n + z * z / 4) ** .5; return (a - b) / (n + z * z), (a + b) / (n + z * z)
def chk(name, T, sel):
    global bad, n
    X = [r for r in R if any(sel(q) for q in r['questions'].split())]; o = [x for x in O if sel(x['question'])]
    pairs = [(len(X), T['unique']), (len(o), T['occurrences'])] + [(sum(r['class'] == c for r in X), T['classes_unique'][c]['n']) for c in 'ABCD']
    if X:
        for c in 'ABCD':
            lo, hi = w(pairs['ABCD'.index(c) + 2][0], len(X)); a, b = T['classes_unique'][c]['wilson95']; pairs.append((abs(max(lo, 0) - a) < 1e-4 and abs(hi - b) < 1e-4, True))
    for a, b in pairs: n += 1; bad += a != b
chk('20', S['pooled_20_regular_runs'], lambda q: q != 'Q-018'); chk('18', S['Q-018_exception_run'], lambda q: q == 'Q-018'); chk('21', S['all_21_runs'], lambda q: True)
for q, T in S['per_question'].items(): chk(q, T, lambda x: x == q)
print('sum of occurrence column equals rows:', sum(int(r['occurrences']) for r in R) == len(O), '| comparisons', n, '| mismatches', bad)
