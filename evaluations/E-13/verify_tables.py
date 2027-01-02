"""Step 6a (corrected). Re-derive every published count from the two CSV files and compare with summary.json.
Usage: python -I verify_tables.py <dir>      Exit code 0 = everything equal, 1 = at least one mismatch or a missing input.
Shares no code with make_tables.py."""
import sys, csv, json, os
from collections import Counter, defaultdict
D = sys.argv[1]
def rd(n): return list(csv.DictReader(open(os.path.join(D, n), encoding='utf-8-sig')))
U, O, S = rd('doi_unique.csv'), rd('doi_occurrences.csv'), json.load(open(os.path.join(D, 'summary.json'), encoding='utf-8'))
n, bad = 0, []
def eq(what, a, b):
    global n
    n += 1
    if a != b: bad.append((what, a, b))
def wilson(k, m, z=1.959963984540054):
    a = k + z * z / 2; b = z * (k * (m - k) / m + z * z / 4) ** .5; return max((a - b) / (m + z * z), 0), (a + b) / (m + z * z)
def share(what, k, m, T):
    eq(what + ' n', k, T['n'])
    if m:
        eq(what + ' share', round(k / m, 4), T['share']); lo, hi = wilson(k, m)
        eq(what + ' interval', abs(lo - T['wilson95'][0]) < 1e-4 and abs(hi - T['wilson95'][1]) < 1e-4, True)
def combine(cs):
    for c in ('D', 'C', 'A', 'B'):
        if c in cs: return c
    return 'U'
eq('not empty', bool(U) and bool(O), True)
for o in O: eq('scope of occurrence ' + o['occurrence_id'], o['scope'], 'Q-018' if o['question'] == 'Q-018' else 'regular20')
def block(name, rows, T):
    g = defaultdict(list)
    for o in rows: g[o['doi']].append(o['class'])
    c = Counter(combine(v) for v in g.values())
    eq(name + ' occurrences', len(rows), T['occurrences']); eq(name + ' unique', len(g), T['unique'])
    for k in 'ABCDU':
        share(name + ' ' + k, c[k], len(g), T['classes_unique'][k]); eq(name + ' occurrences ' + k, sum(o['class'] == k for o in rows), T['classes_occurrences'][k])
    share(name + ' registered', c['A'] + c['B'] + c['U'], len(g), T['registered_unique'])
    eq(name + ' mixed', sum(len(set(v)) > 1 for v in g.values()), T['dois_whose_occurrences_differ'])
    return {d: combine(v) for d, v in g.items()}
byid = {o['occurrence_id']: o for o in O}
for sc in ('regular20', 'Q-018'):
    rows = [o for o in O if o['scope'] == sc]; cl = block(sc, rows, S[sc]); u = [r for r in U if r['scope'] == sc]
    eq(sc + ' rows of doi_unique.csv', sorted(r['doi'] for r in u), sorted(cl))
    for r in u:
        eq('class of ' + r['doi'], r['class'], cl[r['doi']])
        o = byid[r['deciding_occurrence']]                       # no judgement may come from the other scope
        eq('deciding occurrence of ' + r['doi'], (o['scope'], o['doi'], o['class'], o['decided_by']), (sc, r['doi'], r['class'], r['decided_by']))
        eq('occurrences of ' + r['doi'], int(r['occurrences']), sum(x['doi'] == r['doi'] for x in rows))
    eq(sc + ' decided_by', dict(Counter(r['decided_by'] + ' ' + r['class'] for r in u)), S['decided_by_unique'][sc])
    p = Counter(r['published_class'] for r in u); eq(sc + ' published variant', {**{k: p[k] for k in 'ABCDU'}, 'unique': len(u)}, S['variants_' + sc]['published_5f14715'])
c = Counter(r['class'] for r in U if r['scope'] == 'regular20')
eq('corrected variant', {**{k: c[k] for k in 'ABCDU'}, 'unique': sum(c.values())}, S['variants_regular20']['corrected'])
eq('frozen published numbers', [S['variants_regular20']['published_5f14715'][k] for k in ('A', 'B', 'C', 'D', 'unique')], [38, 227, 184, 1, 450])
for q, T in S['per_question'].items(): block(q, [o for o in O if o['question'] == q], T)
reg = defaultdict(set)
for o in O: reg[o['doi']].add(o['class'] in 'CD')
eq('registration is one value per DOI', all(len(v) == 1 for v in reg.values()), True)
T = S['published_totals_over_21_questions']; eq('21 questions unique', len(reg), T['unique']); eq('21 questions registered', sum(v == {False} for v in reg.values()), T['registered'])
s = S['sensitivity_regular20_same_work']; x = {i: byid[i]['class'] for i in ('466', '609')}
eq('sensitivity', (s['main'], s['occurrence 466 read as same work'], s['occurrence 609 undecided']), (c['A'], c['A'] + (x['466'] == 'B'), c['A'] - (x['609'] == 'A')))
for b in bad[:40]: print('MISMATCH', b)
print('comparisons', n, '| mismatches', len(bad))
sys.exit(1 if bad else 0)
