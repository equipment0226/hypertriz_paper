"""Recompute every cost of a CT-01 folder from token_tiers.csv and the price file, and the summary from runs.csv.

usage: python -I recompute_cost.py <folder written by measure_runs.py> <prices.json>

Shares no code with measure_runs.py. Costs are exact decimals: the product of public token counts and list prices must
equal the sum over single requests that measure_runs.py wrote, to the last digit. Exit code 0 = all equal;
1 = a difference, a missing or stale file, or nothing to compare.
A folder of a partial reference (files partial_NNofMM_*) is checked the same way, and also that the name, the label
of every file and the number of runs agree and that conditions.csv fits attempts.csv.
"""
import csv, hashlib, json, os, re, statistics, sys
from datetime import datetime
from collections import defaultdict
from decimal import Decimal as D

KINDS = {'uncached_input': 'base_input', 'cache_write_5m': 'cache_write_5m', 'cache_write_1h': 'cache_write_1h', 'cache_read': 'cache_read'}
TIERS = {'up_to_100000': (0, 100000), 'over_100000': (100001, None)}
PLANNED = ['Q-%03d' % k for k in (*range(1, 15), 16, 17, 19, 30, 31, 32)]
bad, n, prefix = [], 0, ''


def eq(what, a, b):
    global n
    n += 1
    if a != b:
        bad.append('%s: %s against %s' % (what, a, b))


def rd(d, name):
    with open(os.path.join(d, prefix + name), encoding='utf-8-sig', newline='') as f:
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


def check_partial(d, S, runs, attempts):
    have, planned = map(int, re.fullmatch(r'partial_(\d+)of(\d+)_', prefix).groups())
    label = '부분 참고값: %d문항 / 계획 %d문항' % (have, planned)
    eq('status', S['status'], 'partial reference')
    eq('runs in the file name', have, len(runs))
    eq('planned questions in the file name', planned, len(S['questions']))
    if planned == len(PLANNED):
        eq('planned questions', S['questions'], PLANNED)
    eq('a partial reference lacks a question', bool(S['not_settled']), True)
    eq('label of the summary', S['scope'], label)
    for name in ('attempts.csv', 'runs.csv', 'token_tiers.csv', 'conditions.csv'):
        eq('label in ' + name, {r['scope'] for r in rd(d, name)}, {label})
    for name in ('table.md', 'METHOD.md', 'stalls.json'):
        with open(os.path.join(d, prefix + name), encoding='utf-8') as f:
            eq('label in ' + name, label in f.read(), True)
    for a in attempts:
        eq('%s attempt %s left out with a reason' % (a['question'], a['attempt']), bool(a['reason']), True)
    eq('questions not started', S['not_started'], [a['question'] for a in attempts if a['reason'] == 'not started'])
    eq('every question has a row in attempts.csv', set(S['questions']) - {a['question'] for a in attempts}, set())
    key, started = (lambda r: (r['question'], r['attempt'])), [a for a in attempts if a['attempt']]
    cond = {key(c): c for c in rd(d, 'conditions.csv')}
    eq('conditions.csv lists the started attempts', sorted(cond), sorted(key(a) for a in started))
    sec = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
    for r in runs:
        c = cond.get(key(r), {})
        eq(r['question'] + ' start and end in conditions.csv', (c.get('t_start'), c.get('t_end')), (r['t_start'], r['t_end']))
        eq(r['question'] + ' wall time', round(sec(r['t_end']) - sec(r['t_start']), 1), float(r['wall_s']))
        eq(r['question'] + ' silences within the run', 0 <= float(c.get('silent_over_8min_s') or -1) <= float(r['wall_s']) + .1, True)


def main():
    global prefix
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding='utf-8')
    d, prices = sys.argv[1:]
    found = sorted(x for x in os.listdir(d) if re.fullmatch(r'(partial_\d+of\d+_)?summary\.json', x))
    if len(found) != 1:
        sys.exit('MISMATCH the folder must hold exactly one summary, it holds %d' % len(found))
    prefix = found[0][:-len('summary.json')]
    strays = [x for x in os.listdir(d) if re.match(r'partial_\d+of\d+_', x) and not (prefix and x.startswith(prefix))]
    eq('no file of another partial reference', strays, [])
    with open(os.path.join(d, prefix + 'summary.json'), encoding='utf-8') as f:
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
    if prefix:
        check_partial(d, S, runs, attempts)
    if not compared:
        bad.append('no cost was compared')
    for b in bad[:40]:
        print('MISMATCH', b)
    print('status: %s | comparisons %d | costs compared %d | mismatches %d' % (S['status'], n, compared, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
