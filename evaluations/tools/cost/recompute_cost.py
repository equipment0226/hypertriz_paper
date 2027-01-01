"""Recompute every cost of a CT-01 folder from token_tiers.csv and the price file, and the summary from runs.csv.

usage: python -I recompute_cost.py <folder written by measure_runs.py> <prices.json>

Shares no code with measure_runs.py. Costs are exact decimals: the product of public token counts and list prices must
equal the sum over single requests that measure_runs.py wrote, to the last digit. Exit code 0 = all equal;
1 = a difference, a missing or stale file, or nothing to compare.
"""
import csv, hashlib, json, os, statistics, sys
from collections import defaultdict
from decimal import Decimal as D

KINDS = {'uncached_input': 'base_input', 'cache_write_5m': 'cache_write_5m', 'cache_write_1h': 'cache_write_1h', 'cache_read': 'cache_read'}
TIERS = {'up_to_100000': (0, 100000), 'over_100000': (100001, None)}
bad, n = [], 0


def eq(what, a, b):
    global n
    n += 1
    if a != b:
        bad.append('%s: %s against %s' % (what, a, b))


def rd(d, name):
    with open(os.path.join(d, name), encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def cell_price(cell, tiers):
    """The price row of a token cell. None: no price for its longest prompt."""
    lo, hi = TIERS[cell['request_tier']][0], int(cell['longest_prompt'])
    find = lambda x: next((t for t in tiers if t['max_prompt_tokens'] is None or x <= t['max_prompt_tokens']), None)
    a, b = find(lo), find(hi)
    if b is None:
        return None
    if a is not b:
        sys.exit('a price limit lies inside the tier %s: the table is too coarse for this price file' % cell['request_tier'])
    return b


def cost(cells, tiers):
    plain = cached = D(0)
    for c in cells:
        p = cell_price(c, tiers)
        if p is None:
            return None
        p = {k: D(str(v['usd_per_mtok'])) for k, v in p.items() if isinstance(v, dict)}
        out = int(c['output']) * p['output']
        plain += sum(int(c[k]) for k in KINDS) * p['base_input'] + out
        cached += sum(int(c[k]) * p[q] for k, q in KINDS.items()) + out
    return {'list_no_cache_discount': plain / 1000000, 'cache_rates': cached / 1000000}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding='utf-8')
    d, prices = sys.argv[1:]
    with open(os.path.join(d, 'summary.json'), encoding='utf-8') as f:
        S = json.load(f)
    raw = open(prices, 'rb').read()
    eq('price file is the one used', hashlib.sha256(raw).hexdigest(), S['prices_sha256'])
    for name, h in S['files_sha256'].items():
        p = os.path.join(d, name)
        eq(name + ' belongs to this summary', hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else 'missing', h)
    sets = json.loads(raw)['price_sets']
    runs, attempts, cells = rd(d, 'runs.csv'), rd(d, 'attempts.csv'), defaultdict(list)
    for c in rd(d, 'token_tiers.csv'):
        lo, hi = TIERS[c['request_tier']]
        eq('longest prompt lies in its tier', lo <= int(c['longest_prompt']) and (hi is None or int(c['longest_prompt']) <= hi), True)
        cells[(c['question'], c['attempt'])].append(c)
    compared = 0
    for label, rows in (('attempts.csv', attempts), ('runs.csv', runs)):
        for r in rows:
            cs = cells.get((r['question'], r['attempt']))
            if not cs:
                continue
            clean = {c['model'] for c in cs} == {S['model']}
            for m, ps in sets.items():
                got = cost(cs, ps['tiers']) if clean else None
                for conv in ('list_no_cache_discount', 'cache_rates'):
                    w = r['usd_%s__%s' % (m, conv)]
                    if not w and not clean:
                        continue             # another model answered: no cost is given, and the run cannot be chosen
                    eq('%s %s attempt %s %s %s' % (label, r['question'], r['attempt'], m, conv), got and got[conv], D(w) if w else None)
                    compared += bool(w)
    eq('every chosen run has a token table', [r['question'] for r in runs if (r['question'], r['attempt']) not in cells], [])
    for r in runs:
        for role, label in (('leader', 'leader'), ('worker', 'workers')):
            cs = [c for c in cells[(r['question'], r['attempt'])] if c['role'] == role]
            t = lambda *ks: sum(int(c[k]) for c in cs for k in ks)
            for col, ks in (('uncached_input', ['uncached_input']), ('cache_write', ['cache_write_5m', 'cache_write_1h']), ('cache_read', ['cache_read']), ('output', ['output'])):
                eq('%s %s %s' % (r['question'], col, label), t(*ks), int(r[col + '_' + label]))
    # one chosen, eligible attempt per question, and the summary is that of runs.csv
    ch = [(a['question'], a['attempt']) for a in attempts if a['chosen'] == 'True']
    eq('one chosen attempt per question', len({q for q, _ in ch}), len(ch))
    eq('chosen attempts are eligible', all(a['eligible'] == 'True' for a in attempts if a['chosen'] == 'True'), True)
    eq('chosen attempts of the summary', sorted((q, str(k)) for q, k in S['chosen'].items()), sorted(ch))
    if runs:
        eq('runs.csv holds the chosen attempts', sorted((r['question'], r['attempt']) for r in runs), sorted(ch))
    eq('every question is accounted for', sorted([q for q, _ in ch] + S['failed'] + S['not_settled']), sorted(S['questions']))
    for k, T in (S['statistics_over_chosen_runs'] or {}).items():
        v = [float(r[k]) for r in runs if r[k] != '']
        eq('summary ' + k, [len(v)] + [round(f(v), 4) if v else None for f in (statistics.mean, statistics.median, min, max)], [T[x] for x in ('n', 'mean', 'median', 'min', 'max')])
    if not compared:
        bad.append('no cost was compared')
    for b in bad[:40]:
        print('MISMATCH', b)
    print('status: %s | comparisons %d | costs compared %d | mismatches %d' % (S['status'], n, compared, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
