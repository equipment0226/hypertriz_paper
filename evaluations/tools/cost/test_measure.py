"""Self-test of measure_runs.py and recompute_cost.py on invented transcripts.  usage: python -I test_measure.py <prices.json>"""
import csv, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); PRICES = os.path.abspath(sys.argv[1])
H55, H45 = 'claude-haiku-5-5', 'claude-haiku-4-5-20251001'
T = tempfile.mkdtemp(); ok = n = 0
def check(what, a, b=True):
    global ok, n
    n += 1; ok += a == b
    print('ok  ' if a == b else 'FAIL', what, '' if a == b else '%r against %r' % (a, b))
def at(s): return '2027-01-01T10:%02d:%02d.000Z' % divmod(s, 60)
def resp(mid, s, u, model=H55, blocks=None):
    r = {'type': 'assistant', 'timestamp': at(s), 'message': {'id': mid, 'model': model, 'stop_reason': 'end_turn', 'content': blocks or [{'type': 'text', 'text': 'x'}]}}
    if u: i, w5, w1, rd, o = u; r['message']['usage'] = {'input_tokens': i, 'cache_creation_input_tokens': w5 + w1, 'cache_creation': {'ephemeral_1h_input_tokens': w1, 'ephemeral_5m_input_tokens': w5}, 'cache_read_input_tokens': rd, 'output_tokens': o}
    return r
def result(i, s, text): return {'type': 'user', 'timestamp': at(s), 'message': {'content': [{'type': 'tool_result', 'tool_use_id': i, 'content': text}]}}
def use(i, name): return [{'type': 'tool_use', 'id': i, 'name': name, 'input': {}}]
RUN = 'ht-20270101-100000-abcdef'
def session(root, name, start=10, end=600, lead=(1000, 0, 0, 0, 10), work=((1000, 0, 0, 0, 10),), wmodel=H55, wid='w', done_id=RUN, finish=True, nworkers=1):
    d = os.path.join(root, name, 'subagents'); os.makedirs(d)
    L = [resp('l1', start, lead, blocks=use('a', 'mcp__hypertriz__triz_solve')), result('a', start + 1, '# 하위 에이전트 1개를 띄우세요 ' + RUN), resp('l2', start + 2, (0, 0, 0, 0, 1), blocks=use('b', 'Agent')),
         result('b', start + 3, 'ok'), resp('l3', start + 4, (0, 0, 0, 0, 1), blocks=use('c', 'mcp__hypertriz__triz_next'))]
    if finish: L.append(result('c', end, '# 완료: 리포트가 준비되었습니다 ' + done_id))
    def wr(p, rows): open(p, 'w', encoding='utf-8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows))
    wr(os.path.join(root, name, 'main.jsonl'), L)
    for k in range(nworkers):
        wr(os.path.join(d, 'agent-%d.jsonl' % k), [resp('%s%d_%d' % (wid, k, j) if wid != 'l1' else 'l1', start + 5 + j, u, wmodel) for j, u in enumerate(work)])
def go(case, regs, *extra, questions='Q-001'):
    r = os.path.join(T, case + '.reg'); open(r, 'w').write('\n'.join(regs)); out = os.path.join(T, case + '.out')
    p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'measure_runs.py'), os.path.join(T, case), r, os.path.join(T, case + '.col'), PRICES, out, '--questions', questions, *extra], capture_output=True, text=True, encoding='utf-8')
    if p.returncode not in (0, 1, 3) or 'Traceback' in p.stderr: print(p.stderr)
    return p, out
def rd(out, f): return list(csv.DictReader(open(os.path.join(out, f), encoding='utf-8-sig')))
def rec(out): return subprocess.run([sys.executable, '-I', os.path.join(HERE, 'recompute_cost.py'), out, PRICES], capture_output=True, text=True, encoding='utf-8')
COST = 'usd_claude-haiku-5-5__list_no_cache_discount'; CACHED = 'usd_claude-haiku-5-5__cache_rates'
Z = (0, 0, 0, 0, 0)
# 1. the reviewer's counterexample: same totals, different cost. Leader rows cost nothing extra here: priced apart below.
tot = {}
for c, pair in (('rev_a', (100000, 110000)), ('rev_b', (10000, 200000))):
    session(os.path.join(T, c), 's', work=[(x, 0, 0, 0, 10000) for x in pair]); p, out = go(c, ['s|i|Q-001|CT||'])
    a = [r for r in rd(out, 'token_tiers.csv') if r['role'] == 'worker']; price = {'up_to_100000': (.1, .5), 'over_100000': (.5, 2.5)}
    tot[c] = (sum(int(r['uncached_input']) for r in a), sum(int(r['output']) for r in a), sum(int(r['requests']) for r in a if r['request_tier'] == 'over_100000'),
              round(sum(int(r['uncached_input']) * price[r['request_tier']][0] + int(r['output']) * price[r['request_tier']][1] for r in a) / 1e6, 6))
    check(c + ' exit 0', p.returncode, 0); check(c + ' recompute', rec(out).returncode, 0); tot[c + 'run'] = float(rd(out, 'runs.csv')[0][COST])
check('counterexample: same totals', tot['rev_a'][:3] == tot['rev_b'][:3] == (210000, 20000, 1)); check('counterexample: costs', (tot['rev_a'][3], tot['rev_b'][3]), (0.095, 0.131))
check('counterexample: run totals differ by 0.036', round(tot['rev_brun'] - tot['rev_arun'], 6), 0.036)
# 2. boundary with cache kinds: 100,000 is the low tier, 100,001 the high one
session(os.path.join(T, 'edge'), 's', work=[(1, 50000, 20000, 29999, 7), (1, 50000, 20000, 30000, 7)]); p, out = go('edge', ['s|i|Q-001|CT||'])
w = {r['request_tier']: r for r in rd(out, 'token_tiers.csv') if r['role'] == 'worker'}
check('boundary', (w['up_to_100000']['longest_prompt'], w['over_100000']['longest_prompt']), ('100000', '100001')); check('boundary recompute', rec(out).returncode, 0)
hand = (1000 * .1 + 12 * .5 + 1 * .1 + 50000 * .125 + 20000 * .2 + 29999 * .01 + 7 * .5 + 1 * .5 + 50000 * .625 + 20000 * 1 + 30000 * .05 + 7 * 2.5) / 1e6
check('cached cost by hand', round(float(rd(out, 'runs.csv')[0][CACHED]), 12), round(hand, 12))
# 3. tampering and stale files are refused
f = os.path.join(out, 'token_tiers.csv'); s = open(f, encoding='utf-8-sig').read(); open(f, 'w', encoding='utf-8-sig').write(s.replace('50000', '50001', 1)); check('changed token table is refused', rec(out).returncode, 1)
S = json.load(open(os.path.join(out, 'summary.json'), encoding='utf-8')); import hashlib; S['files_sha256']['token_tiers.csv'] = hashlib.sha256(open(f, 'rb').read()).hexdigest(); json.dump(S, open(os.path.join(out, 'summary.json'), 'w'))
q = rec(out); check('wrong cost is found even with a matching hash', (q.returncode, ' cache_rates:' in q.stdout), (1, True))
# 4. eligibility
def one(case, **k):
    session(os.path.join(T, case), 's', **k); p, out = go(case, ['s|i|Q-001|CT||']); r = rd(out, 'attempts.csv')[0]; return p.returncode, r['eligible'], r['reason'], out
for case, k, word in (('neg', dict(start=100, end=92), 'end is not after start'), ('nowork', dict(nworkers=0), 'no workers'), ('nousage', dict(work=(None,)), 'usage missing'), ('zerousage', dict(work=(Z,)), 'usage missing'),
                      ('model', dict(wmodel=H45), 'other model: ' + H45), ('hidden', dict(wmodel=H45, wid='l1', work=((1000, 0, 0, 0, 10),)), 'other model: ' + H45), ('open', dict(finish=False), 'no completion response'),
                      ('otherrun', dict(done_id='ht-20270101-100000-000000'), 'completion belongs to another run')):
    rc, e, why, out = one(case, **k); check('not eligible: ' + case, (rc, e, word in why), (3, 'False', True)); check('no numbers: ' + case, (rd(out, 'runs.csv'), rd(out, 'token_tiers.csv'), json.load(open(os.path.join(out, 'summary.json'), encoding='utf-8'))['statistics_over_chosen_runs']), ([], [], None))
session(os.path.join(T, 'dupw'), 's', wid='l1', lead=(1000, 0, 0, 0, 10), nworkers=1); p, out = go('dupw', ['s|i|Q-001|CT||']); check('same id, same model, same usage: counted once, worker has no own response', 'usage missing' in p.stdout or p.returncode == 0)
# 5. attempts
c = os.path.join(T, 'att'); session(c, 'a1', finish=False); session(c, 'a2'); session(c, 'a3')
p, out = go('att', ['a1|i1|Q-001|CT||', 'a2|i2|Q-001|CT|2|', 'a3|i3|Q-001|CT|3|']); r = rd(out, 'attempts.csv')
check('second attempt chosen, third not', ([x['chosen'] for x in r], p.returncode), (['False', 'True', 'False'], 0)); check('third is beyond the protocol', 'beyond the 2 attempts' in r[2]['reason'])
p, out = go('att', ['a2|i2|Q-001|CT|1|', 'a3|i3|Q-001|CT|2|']); r = rd(out, 'attempts.csv'); check('two good attempts: the first counts', ([x['chosen'] for x in r], len(rd(out, 'runs.csv'))), (['True', 'False'], 1)); check('two good attempts recompute', rec(out).returncode, 0)
p, out = go('att', ['a2|i2|Q-001|CT||', 'a3|i3|Q-001|CT|1|']); check('empty and 1 are the same attempt: refused', (p.returncode, [x['eligible'] for x in rd(out, 'attempts.csv')]), (3, ['False', 'False']))
p, out = go('att', ['a2|i2|Q-001|CT||', 'a2|i2|Q-002|CT||'], questions='Q-001,Q-002'); check('one session for two questions: refused', [x['eligible'] for x in rd(out, 'attempts.csv')], ['False', 'False'])
p, out = go('att', ['a2|i2|Q-001|CT||', 'a3|i3|Q-018|CT||']); check('question outside the list', 'question not in the list' in rd(out, 'attempts.csv')[1]['reason'])
p, out = go('att', ['a2|i2|Q-001|CT||'], questions='Q-001,Q-002'); S = json.load(open(os.path.join(out, 'summary.json'), encoding='utf-8')); check('list not complete: no numbers, no old runs.csv', (p.returncode, S['not_settled'], rd(out, 'runs.csv'), rd(out, 'attempts.csv')[0][COST]), (3, ['Q-002'], [], ''))
session(c, 'b1', finish=False); session(c, 'b2', finish=False); p, out = go('att', ['a2|i2|Q-001|CT||', 'b1|j1|Q-002|CT||', 'b2|j2|Q-002|CT|2|'], '--failed', 'Q-002', questions='Q-001,Q-002'); check('declared failure is settled', (p.returncode, len(rd(out, 'runs.csv')), rec(out).returncode), (0, 1, 0))
p, _ = go('att', ['a2|i2|Q-001|CT||'], '--failed', 'Q-001'); check('a good run cannot be declared failed', p.returncode, 1)
# 6. nothing read: the old output must not survive; collected folder names
p, out = go('att', ['a2|i2|Q-001|CT||']); before = len(rd(out, 'runs.csv')); shutil.move(os.path.join(T, 'att'), os.path.join(T, 'gone')); p, out = go('att', ['a2|i2|Q-001|CT||']); check('missing snapshots: old runs.csv replaced', (before, p.returncode, rd(out, 'runs.csv')), (1, 1, [])); check('nothing to compare is an error', rec(out).returncode, 1)
shutil.move(os.path.join(T, 'gone'), os.path.join(T, 'att'))
for d, a in (('Q-001_CT', 11), ('Q-001_CT_r2', 22)): os.makedirs(os.path.join(T, 'att.col', d)); json.dump({'orders': {'accepted': a}}, open(os.path.join(T, 'att.col', d, 'run.json'), 'w'))
for reg, want in (('a2|i2|Q-001|CT||', '11'), ('a2|i2|Q-001|CT|1|', '11')): p, out = go('att', [reg]); check('folder name for "%s"' % reg, rd(out, 'runs.csv')[0]['accepted_orders'], want)
p, out = go('att', ['a1|i1|Q-001|CT|1|', 'a2|i2|Q-001|CT|2|']); check('folder name for attempt 2', rd(out, 'runs.csv')[0]['accepted_orders'], '22')
shutil.rmtree(T); print('%d of %d checks passed' % (ok, n)); sys.exit(ok != n)
