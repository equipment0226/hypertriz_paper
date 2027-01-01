"""Regression tests for the review's findings on the A/B tools. Made-up records only.

usage: python -I run.py [v2|before] [name part ...]

v2 (default) tests the tools two folders up; every test must pass (exit code 0).
before tests the pristine copies in before/; every test marked with a finding must FAIL there
(exit code 0 when they all do), which shows that the finding is real and that the test sees it.
Tests whose name ends in _ok are controls: they must pass in v2 and are not run on before/.
"""
import contextlib
import csv
import glob
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fixture import *  # noqa

OLD = len(sys.argv) > 1 and sys.argv[1] == 'before'
TOOLS = os.path.join(HERE, 'before') if OLD else os.path.dirname(os.path.dirname(HERE))
JUDGE = os.path.join(TOOLS, 'judge')
PROMPTS = os.path.join(HERE, 'prompts')
BASH = next((p for p in (r'C:\Program Files\Git\bin\bash.exe', r'C:\Program Files\Git\usr\bin\bash.exe') if os.path.exists(p)), shutil.which('bash'))
TESTS = []


def test(where):
    def add(f):
        TESTS.append((f.__name__, where, f))
        return f
    return add


def fw(p):
    return p.replace('\\', '/')


def run(*args, env=None, cwd=None):
    args = [str(a) for a in args]
    first = [BASH, fw(args[0])] if args[0].endswith('.sh') else [sys.executable, '-I', args[0]]
    p = subprocess.run(first + args[1:], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, **(env or {})}, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def rj(*p):
    with open(os.path.join(*p), encoding='utf-8-sig') as f:
        return json.load(f)


def rc(*p):
    with open(os.path.join(*p), encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


QUESTION = {'code': 'Q-904', 'question': '모의 질문', 'fixed': ''}


def collect(t, session, cond='A', replay_list=None, agent=None, out=None, repeat=1, more=()):
    js(os.path.join(t, 'input.json'), QUESTION)
    out = out or os.path.join(t, 'out%d' % len(glob.glob(os.path.join(t, 'out*'))))
    args = [os.path.join(TOOLS, 'eval_collect.py'), session, out, '--question', 'Q-904', '--condition', cond, '--repeat', repeat, '--input-file', os.path.join(t, 'input.json'), *more]
    if replay_list is not None:
        js(os.path.join(t, 'list.json'), replay_list)
        args += ['--replay-file', os.path.join(t, 'list.json')]
    if agent and not OLD:
        args += ['--replay-agent', agent]
    code, log = run(*args)
    assert code == 0, log
    return out, rj(out, 'run.json'), rj(out, 'compliance.json')


def full_run(t, name='s', orders=None, **kw):
    """A finished run of condition A."""
    s = Session(os.path.join(t, name), **kw)
    s.helper(orders or analysis())
    s.helper(tail())
    s.done()
    return s.write()


# ------------------------------------------------------------------ section 3: model rule
def b_run(t, name, model=SONNET, agent='triz-replay-q904-b', change=None, extra=(), more=None, orders=None):
    orders = orders or analysis()
    given = {o: a for o, (_, a) in orders.items()}
    given.update(change or {})
    s = Session(os.path.join(t, name))
    s.helper({**orders, **(more or {})}, {**given, **{o: a for o, (_, a) in (more or {}).items()}}, model, agent, extra=extra)
    s.helper(tail())
    s.done()
    return s.write(), replay(orders)


def models(run_, comp):
    return comp['models']['verdict'] == 'pass' if 'models' in comp else run_['models']['only_expected_model']


@test('3')
def model_rule_allows_transcription(t):
    s, lst = b_run(t, 's')
    _, r, c = collect(t, s, 'B', lst, 'triz-replay-q904-b')
    assert c['replay']['verdict'] == 'pass' and models(r, c), 'a worker that only transcribed voids the run'


@test('3')
def model_rule_blocks_the_rest_ok(t):
    more = {'S1-TC1~b1': (IDEA, {'ideas': [{'idea': 'x'}]})}
    for name, kw in (('solved more', {'more': more}), ('changed', {'change': {'S1~a5': expansion([pair(1)])}}),
                     ('other agent', {'agent': 'general-purpose'}), ('tool', {'extra': [('WebSearch', 'tool_use')]})):
        s, lst = b_run(t, name.replace(' ', ''), **kw)
        _, r, c = collect(t, s, 'B', lst, 'triz-replay-q904-b')
        assert not models(r, c), name
    s = Session(os.path.join(t, 'gen'))
    s.helper(analysis())
    s.helper(tail(), model=SONNET)
    s.done()
    _, r, c = collect(t, s.write())
    assert not models(r, c), 'a generating helper on another model'


# ------------------------------------------------------------------ section 4: collector
@test('4 settings')
def settings_checked(t):
    s = full_run(t, profile='quick', subagents=None)
    _, _, c = collect(t, s)
    assert c.get('settings', {}).get('verdict') == 'violation'


@test('4 run ids')
def run_ids_kept_apart(t):
    s = Session(os.path.join(t, 's'))
    s.helper(analysis())
    s.helper(tail(), run=RUN2)
    s.done()
    _, r, _ = collect(t, s.write())
    assert r['orders']['accepted'] == 5 and not r['looks_complete'], 'answers of another run are counted'


@test('4 completion')
def open_order_blocks_completion(t):
    s = Session(os.path.join(t, 's'))
    s.helper(analysis())
    s.helper(tail())
    s.helper({'S1-TC1~b1': (IDEA, {'ideas': [{'idea': 'x'}]})}, reply='')  # no reply to the submission
    s.done()
    _, r, _ = collect(t, s.write())
    assert r['orders']['open'] == 1 and not r['looks_complete']


@test('4 completion')
def completion_needs_server_response(t):
    s = Session(os.path.join(t, 's'))
    s.helper(analysis())
    s.helper(tail())
    _, r, _ = collect(t, s.write())
    assert not r['looks_complete']


@test('4 unconfirmed')
def unconfirmed_kept_out(t):
    s = Session(os.path.join(t, 's'))
    s.helper({'S1-TC1~b1': (IDEA, {'ideas': [{'idea': 'x'}]}), 'S1-TC2~b2': (IDEA, {'ideas': [{'idea': 'y'}]})}, reply='답 1개를 기록했습니다.\n')
    out, _, _ = collect(t, s.write())
    assert not os.listdir(os.path.join(out, 'answers')) and len(os.listdir(os.path.join(out, 'unconfirmed'))) == 2
    assert not rj(out, 'summary.json')['raw_ideas']['total']


def half_confirmed(t, name, listed, before=False, same=False):
    """Two answers in one call, one recorded by the server's count; a grouping order lists some ideas."""
    s = Session(os.path.join(t, name))
    a, b = idea(0), idea(0) if same else idea(1)
    o = {'S1-TC1~b1': (IDEA, {'ideas': [{'idea': a}]}), 'S1-TC2~b2': (IDEA, {'ideas': [{'idea': b}]})}
    bundle = 'run_id: %s\n# 작업 묶음: 가, 나\n## 주문 group-all~g1 (%s)\n[ideas]\n%s' % (RUN, GROUP, ''.join('- ref: U%d\n  idea: %s\n' % (i + 1, x) for i, x in enumerate(listed)))
    if before:
        s.call(s.lead, T + 'triz_next', {'run_id': RUN}, bundle)
    s.helper(o, reply='답 1개를 기록했습니다.\n')
    if not before:
        s.call(s.lead, T + 'triz_next', {'run_id': RUN}, bundle)
    out, _, _ = collect(t, s.write())
    return {r['order_id']: (r['outcome'], r['confirmed_by']) for r in rc(out, 'orders.csv') if r['order_id'].startswith('S1-')}


@test('add1 unconfirmed')
def answer_listed_in_a_later_order_is_confirmed(t):
    got = half_confirmed(t, 's', [idea(0)])
    assert got == {'S1-TC1~b1': ('accepted', 'later order'), 'S1-TC2~b2': ('not_recognised', '')}, got


@test('add1 unconfirmed')
def later_order_rule_needs_proof_ok(t):
    for name, kw in (('not listed', {'listed': [idea(2)]}), ('cut short', {'listed': [idea(0)[:20]]}), ('listed before', {'listed': [idea(0)], 'before': True}), ('same text twice', {'listed': [idea(0)], 'same': True})):
        got = half_confirmed(t, name.replace(' ', ''), **kw)
        assert {x[0] for x in got.values()} == {'accepted_unconfirmed'}, (name, got)


@test('4 unconfirmed')
def broken_answer_under_a_short_name_is_read(t):
    """Found in the real records: two answers keyed without the order suffix, with brackets missing."""
    s = Session(os.path.join(t, 's'))
    o = {'S1-TC1~b1': (IDEA, {'ideas': [{'idea': 'x'}]}), 'S1-TC2~b2': (IDEA, {'ideas': [{'idea': 'y'}]})}
    s.helper(o, {'x': 1}, reply='답 2개를 기록했습니다.\n')
    for row in s.helpers[0][0]:
        for b in row.get('message', {}).get('content') or []:
            if isinstance(b, dict) and b.get('name', '').endswith('submit'):
                b['input']['answers'] = '{"S1-TC1":{"ideas":[{"idea":"x"}]},"S1-TC2":{"ideas":[{"idea":"y"]}}'
    out, r, _ = collect(t, s.write())
    assert r['orders']['accepted'] == 2 and rj(out, 'summary.json')['raw_ideas']['total'] == 2


@test('4 local problems')
def original_pair_exactly_one(t):
    for n, pairs in enumerate(([], [pair(1, False)], [pair(0), pair(0)])):
        _, _, c = collect(t, full_run(t, 's%d' % n, analysis(pairs=pairs)), 'B')
        assert c['one_local_problem_per_scope']['verdict'] == 'violation', pairs
    _, _, c = collect(t, full_run(t, 'x'), 'B')
    assert c['one_local_problem_per_scope']['verdict'] == 'pass'


@test('4 local problems')
def missing_scope_and_downstream_reported(t):
    o = analysis()
    o['scopes1~a4'] = (PICK, {'selected': ['S1', 'S2']})
    _, _, c = collect(t, full_run(t, 's', o), 'B')
    assert c['one_local_problem_per_scope']['verdict'] == 'violation', 'scope S2 has no answer'
    o = {**analysis(), 'S1-IFR1-TC1~b9': (IDEA, {'ideas': [{'idea': 'x'}]})}
    _, _, c = collect(t, full_run(t, 's2', o), 'B')
    assert c['one_local_problem_per_scope']['verdict'] == 'violation', 'an order rests on an added pair'


@test('4 resource depth')
def resource_depth_checked(t):
    cases = {'empty': resource(catalog=[]), 'missing R9': resource(refs=['R1', 'R9']), 'depth 1.5': resource(depth=1.5)}
    got = {k: collect(t, full_run(t, 's%d' % n, analysis(res=v)), 'C')[2]['depth_2_off']['verdict'] for n, (k, v) in enumerate(cases.items())}
    assert set(got.values()) == {'violation'}, got
    assert collect(t, full_run(t, 'x'), 'C')[2]['depth_2_off']['verdict'] == 'pass'


@test('4 tool blocks')
def server_tool_blocks_seen(t):
    s = Session(os.path.join(t, 's'))
    s.helper(analysis(), extra=[('web_search', 'server_tool_use'), (T + 'triz_next', 'mcp_tool_use')])
    _, _, c = collect(t, s.write())
    assert c['helper_tools']['verdict'] == 'violation' and len(c['helper_tools']['outside_allowed']) == 2


@test('4 stale files')
def no_file_of_an_earlier_collection(t):
    s = full_run(t)
    put(os.path.join(t, 'r.md'), 'old')
    out, _, _ = collect(t, s, out=os.path.join(t, 'o'), more=['--report-file', os.path.join(t, 'r.md')])
    collect(t, s, out=out)
    assert not os.path.exists(os.path.join(out, 'report.md'))


@test('4 overwriting')
def another_run_does_not_overwrite(t):
    out, _, _ = collect(t, full_run(t, 'one'), out=os.path.join(t, 'o'))
    code, _ = run(os.path.join(TOOLS, 'eval_collect.py'), full_run(t, 'two', run=RUN2), out, '--question', 'Q-904', '--condition', 'A')
    assert code != 0 and rj(out, 'run.json')['run_id'] == RUN


@test('2l memory index')
def memory_index_length_recorded(t):
    s = Session(os.path.join(t, 's'))
    s.helper(analysis(), memory=541)
    s.helper(tail(), memory=861)
    _, r, _ = collect(t, s.write())
    assert (r['memory_index']['chars_min'], r['memory_index']['chars_max']) == (541, 861) and 'xxxx' not in json.dumps(r)


@test('2d merged counts')
def second_review_level_counts(t):
    """Two first reviews and a second one: unique solutions are the families of the last level."""
    fam = lambda n: {'families': [{'principle': 'p%d' % i, 'lead': 'E%d' % (i + 1), 'same': [], 'options': []} for i in range(n)]}
    s = Session(os.path.join(t, 's'))
    o = {'review-all~r1': (GROUP, fam(3)), 'review-all~r2': (GROUP, fam(4)), 'review-all~r3': (GROUP, fam(5))}
    s.helper(o)
    bundle = ''.join('## 주문 %s (%s)\n[entries]\n%s' % (k, GROUP, ''.join('- ref: E%d\n  name: n%d\n%s  original: t\n' % (i + 1, i, '  principle: p%d\n' % i if k.endswith('r3') else '') for i in range(7)))
                     for k in o)
    s.call(s.helpers[0][0], T + 'triz_next', {'run_id': RUN}, 'run_id: %s\n# 작업 묶음: a, b\n%s' % (RUN, bundle))
    s.done('원 아이디어 9개 → 고유 해법 4개 → 심층 연구 2개')
    out, _, _ = collect(t, s.write())
    m = rj(out, 'summary.json')['merging']
    assert m['unique_solutions'] == 5 and m.get('families_final_level') == 5 and m['closing_line_unique_solutions'] == 4, m


@test('4 batch collection')
def batch_collection_exit_codes(t):
    sh = os.path.join(TOOLS, 'eval_collect_all.sh')
    put(os.path.join(t, 'empty.txt'), '')
    put(os.path.join(t, 'lost.txt'), fw(os.path.join(t, 'nowhere')) + '|Q-904|A||\n')
    codes = [run(sh, fw(os.path.join(t, x)), fw(os.path.join(t, 'out')))[0] for x in ('none.txt', 'empty.txt', 'lost.txt')]
    assert all(codes), codes
    assert len(set(codes)) == 3, codes


@test('4 batch collection')
def batch_collection_passes_the_input(t):
    js(os.path.join(t, 'in', 'Q904_input.json'), QUESTION)
    put(os.path.join(t, 'list.txt'), fw(full_run(t)) + '|Q-904|A|||2|\n')
    code, log = run(os.path.join(TOOLS, 'eval_collect_all.sh'), fw(os.path.join(t, 'list.txt')), fw(os.path.join(t, 'out')), *([] if OLD else [fw(os.path.join(t, 'in'))]))
    c = glob.glob(os.path.join(t, 'out', '*', 'compliance.json'))
    assert code == 0 and rj(c[0])['input']['verdict'] == 'pass', log
    assert os.path.basename(os.path.dirname(c[0])) == 'Q-904_A_r1_a2_' + RUN


@test('4 publication check')
def privacy_check_needs_a_target(t):
    os.makedirs(os.path.join(t, 'empty'))
    assert run(os.path.join(TOOLS, 'eval_privacy_check.py'), os.path.join(t, 'empty'))[0] != 0
    assert run(os.path.join(TOOLS, 'eval_privacy_check.py'), os.path.join(t, 'nowhere'))[0] != 0


# ------------------------------------------------------------------ section 4: replay list and gate
def sources(t):
    """Collected runs: A, and C whose reader-needs stage came from A."""
    a, _, _ = collect(t, full_run(t, 'A'), 'A', out=os.path.join(t, 'cA'))
    o = analysis()
    lst = replay({k: o[k] for k in ('Q1~a1', 'Q1~a2')}, kind='stage1')
    s = Session(os.path.join(t, 'C'), run=RUN2)
    s.helper({k: o[k] for k in ('Q1~a1', 'Q1~a2')}, agent='triz-replay-q904-c')
    s.helper({k: v for k, v in o.items() if not k.startswith('Q1')})
    s.helper(tail())
    s.done()
    c, _, _ = collect(t, s.write(), 'C', lst, 'triz-replay-q904-c', out=os.path.join(t, 'cC'))
    for arm in 'abcd':
        put(os.path.join(t, 'agents', 'triz-worker-h45-%s.md' % arm), 'tools: %striz_next, %striz_submit\n' % (T, T))
    return a, c


def make(t, kind, src, arm, base=None, name='triz-replay-x'):
    n = len(glob.glob(os.path.join(t, 'list_*.json')))
    p = os.path.join(t, 'list_%d.json' % n)
    code, log = run(os.path.join(TOOLS, 'make_replay.py'), kind, src, name + str(n), arm, os.path.join(t, 'agents'), p, *([base] if base else []))
    return code, log, p


@test('4 replay source')
def replay_list_source_fixed(t):
    a, c = sources(t)
    other = os.path.join(t, 'cOther')
    shutil.copytree(a, other)
    for f in ('run.json', 'compliance.json'):
        x = rj(other, f)
        if f == 'run.json':
            x.update(question='Q-905', run_id='ht-20270101-000009-cccccc')
        js(os.path.join(other, f), x)
    assert make(t, 'analysis', c, 'd', other)[0] != 0, 'the reader stage of another question was taken'
    assert make(t, 'stage1', a, 'b')[0] != 0, 'B was given a first-stage list'
    assert make(t, 'analysis', a, 'd')[0] != 0, 'D was built from A'
    assert make(t, 'analysis', c, 'b')[0] != 0, 'B was built from C'


@test('4 replay source')
def replay_list_built_ok(t):
    a, c = sources(t)
    code, log, p = make(t, 'analysis', c, 'd', a)
    assert code == 0, log
    d = rj(p)
    assert len(d['entries']) == 5 and {e['source_run'] for e in d['entries'] if e['stage'] == READ} == {RUN} and {e['source_run'] for e in d['entries'] if e['stage'] != READ} == {RUN2}
    assert run(os.path.join(TOOLS, 'make_replay.py'), 'check', p, 'd', c, a)[0] == 0
    d['entries'].pop()
    js(p, d)
    assert run(os.path.join(TOOLS, 'make_replay.py'), 'check', p, 'd', c, a)[0] == 1


@test('4 replay source')
def replay_list_needs_every_scope(t):
    o = analysis()
    o['scopes1~a4'] = (PICK, {'selected': ['S1', 'S2']})
    a, _, _ = collect(t, full_run(t, 'A', o), 'A', out=os.path.join(t, 'cA'))
    for arm in 'abcd':
        put(os.path.join(t, 'agents', 'triz-worker-h45-%s.md' % arm), 'tools: %striz_next, %striz_submit\n' % (T, T))
    assert make(t, 'analysis', a, 'b')[0] != 0, 'scope S2 was chosen and has no answer'


def gate(t, session, lst, q='Q-904', cond='B', run_id=RUN2, agent='triz-replay-q904-b', sid='11111111'):
    """The gate on made-up folders. The old script has fixed folders in it: a copy with these
    replaced is run, never the script itself."""
    sc, work, proj = (fw(os.path.join(t, x)) for x in ('scratch', 'work', 'project'))
    for d in (sc + '/eval/sessions', work, proj):
        os.makedirs(d, exist_ok=True)
    js(sc + '/eval/Q904_input.json', QUESTION)
    shutil.copyfile(os.path.join(session, 'main.jsonl'), '%s/%s.jsonl' % (proj, sid))
    with open('%s/%s.jsonl' % (proj, sid), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'type': 'user', 'message': {'content': '반드시 `%s`' % agent}}, ensure_ascii=False) + '\n')
    shutil.copytree(os.path.join(session, 'subagents'), '%s/%s/subagents' % (proj, sid), dirs_exist_ok=True)
    js(work + '/list.json', lst)
    if OLD:
        with open(os.path.join(TOOLS, 'replay_gate.sh'), encoding='utf-8') as f:
            x = f.read()
        x, n = re.subn(r'^([SRP])="[^"]*"', lambda m: '%s="%s"' % (m[1], {'S': sc, 'R': work, 'P': proj}[m[1]]), x, flags=re.M)
        assert n == 3 and 'claude-pzs8' not in x and '904774838731' not in x.replace(sc, '')
        os.makedirs(sc + '/tools', exist_ok=True)
        shutil.copyfile(os.path.join(TOOLS, 'eval_collect.py'), sc + '/tools/eval_collect.py')
        put(sc + '/tools/eval_snapshot.sh', 'd="$EVAL_SESSIONS/$1"; mkdir -p "$d"; cp "%s/$2.jsonl" "$d/main.jsonl"; cp -r "%s/$2/subagents" "$d/"\n' % (proj, proj))
        put(sc + '/eval/registry.txt', '') if not os.path.exists(sc + '/eval/registry.txt') else None
        put(sc + '/gate.sh', x)
        code, log = run(sc + '/gate.sh', agent, q, cond, '-', 'list.json')
    else:
        code, log = run(os.path.join(TOOLS, 'replay_gate.sh'), agent, q, cond, '-', 'list.json', run_id,
                        env={'GATE_SCRATCH': sc, 'GATE_WORK': work, 'GATE_PROJECT': proj, 'GATE_COLLECTED': fw(os.path.join(t, 'coll'))})
    return code, log, sc


def gate_run(t, name='B', orders=None, listed=None, reject=None, run_id=RUN2, **solve):
    if not os.path.exists(os.path.join(t, 'coll', 'A')):
        collect(t, full_run(t, 'A'), 'A', out=os.path.join(t, 'coll', 'A'))
    o = orders or analysis()
    s = Session(os.path.join(t, name), run=run_id, **solve)
    s.helper({**o, **(reject or {})}, model=SONNET, agent='triz-replay-q904-b', returned=list(reject or {}))
    return s.write(), replay(listed or o)


@test('4 gate')
def gate_passes_a_clean_replay_ok(t):
    code, log, sc = gate(t, *gate_run(t))
    assert code == 0 and log.startswith('GATE PASS 5/5'), log


@test('4 list completeness')
def gate_rejects_a_short_list(t):
    o = dict(list(analysis().items())[:1])
    code, log, _ = gate(t, *gate_run(t, orders=o))
    assert 'GATE PASS' not in log, log


@test('4 list completeness')
def gate_rejects_an_unlisted_returned_order(t):
    code, log, _ = gate(t, *gate_run(t, reject={'S2~b7': (EXP, expansion([pair(scope='S2')], 'S2'))}))
    assert 'GATE PASS' not in log, log


@test('4 settings')
def gate_checks_input_and_settings(t):
    code, log, _ = gate(t, *gate_run(t, question='다른 질문', profile='quick'))
    assert 'GATE PASS' not in log, log


@test('4 exit codes')
def gate_failure_has_an_exit_code(t):
    s, lst = gate_run(t)
    lst['entries'][0]['answer'] = {'problems': []}
    code, log, _ = gate(t, s, lst)
    assert 'GATE FAIL' in log and code != 0, (code, log)


@test('4 overwriting')
def second_attempt_has_its_own_folder(t):
    s, lst = gate_run(t)
    gate(t, s, lst)
    s2, _ = gate_run(t, 'B2', run_id='ht-20270101-000002-dddddd')
    _, log, sc = gate(t, s2, lst, run_id='ht-20270101-000002-dddddd', sid='22222222')
    with open(sc + '/eval/registry.txt', encoding='utf-8') as f:
        names = [x.split('|')[0] for x in f if x.strip()]
    assert len(names) == 2 == len(set(names)) and all(os.path.isdir(sc + '/eval/sessions/' + n) for n in names), (names, log)


# ------------------------------------------------------------------ section 5: judging
def solutions(q, label, n, origin='original', row='S1-IFR0'):
    return [{'question': q, 'run': label, 'solution_id': ('N%d' if label == 'BASE' else 'S1-U%d') % (i + 1), 'title': '%s 방안 %d' % (label, i), 'principle': '', 'mechanism': '원리 %s %d 설명' % (label, i),
             'implementation': '구현 %s %d 글' % (label, i), 'rows': [{'row': row, 'kind': origin, 'ideas': 1}], 'origin': origin, 'origin_ideation': origin, 'raw_idea_count': 1, 'raw_refs': ['U%d' % (i + 1)],
             'merge_stage': 'single_call' if label == 'BASE' else 'merge_review'} for i in range(n)]


OKAY = {'verdict': 'pass'}
RID = {'A': 'ht-20270101-000000-00000a', 'A_r2': 'ht-20270101-000000-00000e', 'B': 'ht-20270101-000000-00000b', 'C': 'ht-20270101-000000-00000c', 'D': 'ht-20270101-000000-00000d'}


class Judging:
    """A manifest with made-up solutions, and replies that find everything useful."""

    def __init__(self, t, questions=('Q-904',), labels=('A', 'A_r2', 'B', 'C', 'D', 'BASE'), base_pass=True, comp=None, rid=None, sols=None):
        self.t, self.m = t, os.path.join(t, 'manifest.json')
        man = {'questions': {}, 'baseline_answers': 'answers.csv'}
        js(os.path.join(t, 'input.json'), QUESTION)
        rows = []
        for q in questions:
            e = {'input': 'input.json', 'solutions': {}, 'runs': {}, 'tokens': {}, 'sources': list(labels)}
            for x in labels:
                p = 'sol/%s_%s.jsonl' % (q, x)
                put(os.path.join(t, p), ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in (sols or {}).get((q, x)) or solutions(q, x, 2)))
                e['solutions'][x] = p
                if x == 'BASE':
                    with open(os.path.join(t, p), 'rb') as f:
                        h = hashlib.sha256(f.read()).hexdigest()
                    rows.append({'question': q, 'pass': int(base_pass), 'model_ok': int(base_pass), 'solutions': 2, 'output_tokens': 5, 'answer_chars': 9, 'problems': '', 'solutions_sha256': h})
                    continue
                d = 'runs/%s_%s' % (q, x)
                js(os.path.join(t, d, 'run.json'), {'question': q, 'condition': x[0], 'repeat': 2 if x == 'A_r2' else 1, 'run_id': (rid or {}).get((q, x), RID[x]), 'output_tokens_total': 100, 'looks_complete': True,
                                                    'models': {'only_expected_model': True}})
                c = {k: dict(OKAY) for k in ('completion', 'input', 'settings', 'models', 'helper_tools', 'depth_2_off', 'one_local_problem_per_scope')}
                if x != 'A':
                    c['replay'] = {'verdict': 'pass', 'entries': [{'stage': EXP, 'label': 'S1', 'identical': True}]}
                c.update((comp or {}).get((q, x)) or {})
                js(os.path.join(t, d, 'compliance.json'), c)
                js(os.path.join(t, d, 'tokens.json'), {'without_redefinition': 80, 'without_redefinition_and_analysis': 60})
                e['runs'][x], e['tokens'][x] = d, d + '/tokens.json'
            e['verification'] = 'verification.csv'
            man['questions'][q] = e
        if rows:
            for name in ('verification.csv', 'answers.csv'):
                put(os.path.join(t, name), ','.join(rows[0]) + '\n' + ''.join(','.join(str(v) for v in r.values()) + '\n' for r in rows))
        js(self.m, man)
        self.man = man

    def work(self, q):
        return os.path.join(self.t, 'work', q)

    def tool(self, name, *args):
        return run(os.path.join(JUDGE, name), *args)

    def batches(self, q):
        code, log = self.tool('make_batches.py', self.m, q, self.work(q), '--prompts', PROMPTS)
        assert code == 0, log
        return rj(self.work(q), 'private', 'batches.json')['batches']

    def reply(self, q, b, v=(1, 1, 2), batch=None, retry=False):
        js(os.path.join(self.work(q), 'verdicts', b['batch'] + ('.retry1' if retry else '') + '.json'),
           {'batch': batch or b['batch'], 'verdicts': [{'key': k, 'G': v[0], 'C': v[1], 'M': v[2]} for k in b['keys']]})

    def merge(self, q, *more):
        return self.tool('merge_verdicts.py', self.m, q, self.work(q), *([] if not OLD else ['--prompts', PROMPTS]), *more)

    def groups(self, q):
        return rj(self.work(q), 'private', 'group_batches.json')['batches']

    def group(self, q, g, batch=None, split=False, retry=False):
        ks = [[k] for k in g['keys']] if split else [g['keys']]
        js(os.path.join(self.work(q), 'groups', g['batch'] + ('.retry1' if retry else '') + '.json'), {'batch': batch or g['batch'], 'groups': [{'principle': 'p', 'keys': x} for x in ks]})

    def judged(self, q, groups=True):
        for b in self.batches(q):
            self.reply(q, b)
        code, log = self.merge(q)
        assert code == 0, log
        for g in self.groups(q) if groups else []:
            self.group(q, g, split=True)

    def analyse(self, *more):
        out = os.path.join(self.t, 'analysis')
        shutil.rmtree(out, ignore_errors=True)
        code, log = self.tool('analyze.py', self.m, os.path.join(self.t, 'work'), out, '--resamples', 50, *more)
        return code, log, out

    def n(self, out, contrast='A-B', way=None, measure='useful_principles'):
        r = [r for r in rc(out, 'contrasts.csv') if r['contrast'] == contrast and r['measure'] == measure and r['set'] == (way or ('all usable runs' if OLD else 'as planned'))]
        return int(r[0]['n']) if r else 0


@test('5 verdicts')
def wrong_batch_id_is_not_counted(t):
    j = Judging(t)
    bs = j.batches('Q-904')
    for b in bs:
        j.reply('Q-904', b, batch='J2')
        j.reply('Q-904', b, (0, 0, 0), retry=True)
    code, log = j.merge('Q-904')
    got = {r['useful'] for r in rc(j.work('Q-904'), 'tables', 'verdicts.csv')}
    assert got == {'0'}, 'the reply with the wrong batch id was counted'
    assert all(r['file'].endswith('.retry1.json') for r in rc(j.work('Q-904'), 'private', 'accepted.csv'))


@test('5 verdicts')
def valid_original_beats_the_retry(t):
    j = Judging(t)
    for b in j.batches('Q-904'):
        j.reply('Q-904', b)
        j.reply('Q-904', b, (0, 0, 0), retry=True)
    assert j.merge('Q-904')[0] == 0
    assert {r['useful'] for r in rc(j.work('Q-904'), 'tables', 'verdicts.csv')} == {'1'}
    assert all('retry' not in r['file'] for r in rc(j.work('Q-904'), 'private', 'accepted.csv'))


@test('5 grouping')
def wrong_grouping_reply_is_not_counted(t):
    j = Judging(t)
    j.judged('Q-904', groups=False)
    for g in j.groups('Q-904'):
        j.group('Q-904', g, batch='Pffffffff', split=True)
        j.group('Q-904', g, retry=True)
    code, log, out = j.analyse()
    assert code == 0 and {r['useful_principles'] for r in rc(out, 'runs.csv')} == {'1'}, log


@test('5 grouping')
def grouping_needs_three_rounds(t):
    j = Judging(t, ('Q-904', 'Q-905'))
    j.judged('Q-904')
    j.judged('Q-905')
    for g in j.groups('Q-905')[1:]:
        os.remove(os.path.join(j.work('Q-905'), 'groups', g['batch'] + '.json'))
    code, log, out = j.analyse()
    assert code == 0 and j.n(out) == 1, 'one of three rounds was enough'
    assert [r['question'] for r in rc(out, 'held.csv')] == ['Q-905']


@test('5 baseline')
def failed_baseline_stays_out(t):
    j = Judging(t, base_pass=False)
    j.judged('Q-904')
    code, log, out = j.analyse()
    assert code != 0 or j.n(out, 'A-BASE') == 0, 'an answer that failed verification is in A-BASE'


@test('5 baseline')
def baseline_needs_table_and_hash_ok(t):
    for n, change in enumerate(('table', 'hash')):
        d = os.path.join(t, str(n))
        j = Judging(d)
        if change == 'table':
            j.man['questions']['Q-904'].pop('verification')
            js(j.m, j.man)
        else:
            with open(os.path.join(d, 'verification.csv'), encoding='utf-8') as f:
                x = f.read()
            put(os.path.join(d, 'verification.csv'), re.sub(r'[0-9a-f]{64}', '0' * 64, x))
        j.judged('Q-904')
        code, log, out = j.analyse()
        assert code == 0 and j.n(out) == 0 and len(rc(out, 'held.csv')) == 1, log


@test('5 hashes')
def changed_input_stops_the_tools(t):
    for n, (name, at) in enumerate((('input', 'input.json'), ('solution', 'sol/Q-904_B.jsonl'), ('run', 'runs/Q-904_B/compliance.json'), ('batch', None))):
        d = os.path.join(t, str(n))
        j = Judging(d)
        j.judged('Q-904')
        p = os.path.join(d, at) if at else glob.glob(os.path.join(j.work('Q-904'), 'judge', '*.md'))[0]
        with open(p, encoding='utf-8') as f:
            x = f.read()
        put(p, x.replace('모의 질문', '바뀐 질문').replace('원리 B', '다른 원리 B').replace('"pass"', '"pass" '))
        assert j.merge('Q-904')[0] != 0, name + ': merged although it changed'
        assert j.analyse()[0] != 0, name + ': analysed although it changed'


@test('5 hashes')
def changed_reply_stops_the_analysis(t):
    j = Judging(t)
    j.judged('Q-904')
    j.reply('Q-904', rj(j.work('Q-904'), 'private', 'batches.json')['batches'][0], (0, 0, 0))
    assert j.analyse()[0] != 0, 'a verdict file was changed after the merge'


@test('5 audit')
def audit_without_judges_fails(t):
    put(os.path.join(t, 'tasks.tsv'), 'batch\tfile\treply\nJ1\t%s\t%s\n' % (fw(os.path.join(t, 'J1.md')), fw(os.path.join(t, 'J1.json'))))
    put(os.path.join(t, 'snap', 'main.jsonl'), json.dumps({'type': 'assistant', 'message': {'id': 'm', 'model': 'claude-sonnet-5-6', 'stop_reason': 'end_turn', 'content': []}}) + '\n')
    code, log = run(os.path.join(JUDGE, 'audit_judges.py'), os.path.join(t, 'snap'), os.path.join(t, 'tasks.tsv'), os.path.join(t, 'o.csv'))
    assert code != 0, log


@test('5 baseline splitter')
def skipped_number_is_not_joined(t):
    sys.path.insert(0, JUDGE)
    try:
        for m in ('extract_baseline', 'judge_lib'):
            sys.modules.pop(m, None)
        x = importlib.import_module('extract_baseline')
    finally:
        sys.path.remove(JUDGE)
    opt = '## %d. 방안 이름 %d\n- 작동 원리: 원리 %d\n- 구현 방법: 구현 %d\n\n'
    recs, _, problems = x.records(opt % (1, 1, 1, 1) + opt % (3, 3, 3, 3), 'Q-904')
    assert len(recs) == 2 and problems, 'options 1 and 3 were joined and called clean'
    steps = '## 1. 첫째\n- 작동 원리: 원리\n- 구현 방법:\n\n## 2. 둘째\n- 작동 원리: 원리\n- 구현 방법: 구현\n'
    assert len(x.records(steps.replace('방법:\n\n', '방법:\n 1. 가\n 2. 나\n\n'), 'Q-904')[0]) == 2


def merged_run(t, refs_of_variants, reviewed, families, ideas=2, blank=None, group=None):
    """A collected folder with raw ideas, a grouping answer and a review; and its session."""
    o = {'S1-TC1~b1': (IDEA, {'ideas': [{'idea': '아이디어 %d 번의 글은 이렇게 길고 서로 다르다 %s' % (i, 'abcdef'[i] * 30)} for i in range(ideas)]}),
         'group-all~g1': (GROUP, group or {'groups': [{'intervention': '개입 %d' % i, 'causal_path': '경로', 'variants': [{'name': '변형 %d' % i, 'refs': r}]} for i, r in enumerate(refs_of_variants)]}),
         'review-all~r1': (GROUP, {'families': families})}
    if blank is not None:
        o['S1-TC1~b1'][1]['ideas'][blank]['idea'] = ''
    s = Session(os.path.join(t, 's'))
    s.helper(o)
    text = ''.join('- ref: E%d\n%s  original: %s\n' % (n + 1, '  name: %s\n  path: 경로\n' % name if name else '', idea) for n, (name, idea) in enumerate(reviewed))
    s.call(s.helpers[0][0], T + 'triz_next', {'run_id': RUN}, 'run_id: %s\n## 주문 review-all~r1 (%s)\n[entries]\n%s' % (RUN, GROUP, text))
    s.helper(tail())
    s.done()
    d = s.write()
    out, _, _ = collect(t, d)
    code, log = run(os.path.join(JUDGE, 'build_refs.py'), d, out, os.path.join(t, 'refs.json'))
    assert code == 0, log
    code, log = run(os.path.join(JUDGE, 'extract_solutions.py'), out, os.path.join(t, 'sol.jsonl'), '--refs', os.path.join(t, 'refs.json'))
    assert code == 0, log[-800:]
    with open(os.path.join(t, 'sol.jsonl'), encoding='utf-8') as f:
        return [json.loads(x) for x in f], rj(t, 'sol.jsonl.summary.json')


def idea(i):
    return '아이디어 %d 번의 글은 이렇게 길고 서로 다르다 %s' % (i, 'abcdef'[i] * 30)


@test('5 mapping')
def lost_raw_idea_is_reported(t):
    fam = lambda *e: [{'principle': 'p%s' % x, 'lead': x, 'same': [], 'options': []} for x in e]
    sols, s = merged_run(t, [['U1'], ['U2']], [('개입 0 — 변형 0', idea(0))], fam('E1'))
    assert s.get('resolved') is False and s['coverage']['missing'] == 1, 'idea U2 is in no solution and nothing says so'
    assert [r['ref'] for r in rc(t, 'sol.jsonl.coverage.csv') if r['status'] == 'missing'] == ['U2']


def one(name, refs, **more):
    return {'intervention': name, 'causal_path': '경로', 'variants': [{'name': '변형', 'refs': refs}], **more}


FAM = lambda *e: [{'principle': 'p%s' % x, 'lead': x, 'same': [], 'options': []} for x in e]


@test('add1 mapping')
def group_left_with_partial_refs_keeps_them(t):
    g = {'groups': [one('개입 0', ['U1', 'U2']), one('개입 1', ['U1'], partial_refs=['U3'])]}
    sols, s = merged_run(t, None, [('개입 0 — 변형', idea(0)), ('개입 1', idea(2))], FAM('E1', 'E2'), 3, group=g)
    assert s['resolved'] and [r['raw_refs'] for r in sols] == [['U1', 'U2'], ['U3']], s


@test('add1 mapping')
def excluded_idea_has_a_status_of_its_own(t):
    g = {'groups': [one('개입 0', ['U1'])], 'excluded': [{'ref': 'U2', 'kind': 'constraint_violation'}]}
    sols, s = merged_run(t, None, [('개입 0 — 변형', idea(0))], FAM('E1'), group=g)
    assert s['resolved'] and len(sols) == 1 and [r['status'] for r in rc(t, 'sol.jsonl.coverage.csv')] == ['merged', 'excluded in grouping'], s


@test('add1 mapping')
def entry_number_that_never_was_points_to_nothing(t):
    fam = [{'principle': 'p', 'lead': 'E1', 'same': ['E9'], 'options': []}, {'principle': 'q', 'lead': 'E2', 'same': [], 'options': []}]
    sols, s = merged_run(t, [['U1'], ['U2']], [('개입 0 — 변형 0', idea(0)), ('개입 1 — 변형 1', idea(1))], fam)
    assert s['resolved'] and s['named_but_never_listed'] == ['review-all~r1:E9'] and len(sols) == 2, s


@test('add1 mapping')
def listed_entry_that_cannot_be_read_still_holds_ok(t):
    sols, s = merged_run(t, [['U1'], ['U2']], [('개입 0 — 변형 0', idea(0)), ('다른 이름', '모르는 글')], FAM('E1', 'E2'))
    assert not s['resolved'] and s['unresolved_entries'] == ['review-all~r1:E2'], s


@test('add1 mapping')
def element_without_text_takes_no_number(t):
    sols, s = merged_run(t, [['U1'], ['U2']], [('개입 0 — 변형 0', idea(0)), ('개입 1 — 변형 1', idea(2))], FAM('E1', 'E2'), 3, blank=1)
    assert s['resolved'] and s['raw_ideas'] == 2 and [r['implementation'] for r in sols] == [idea(0), idea(2)], s
    assert rj(t, 'out0', 'summary.json')['raw_ideas']['total'] == 2


@test('add1 mapping')
def text_in_place_of_a_number_is_passed_over(t):
    g = {'groups': [one('개입 0', ['U1'], partial_refs=['조건의 글']), one('개입 1', ['U2'])]}
    sols, s = merged_run(t, None, [('개입 0 — 변형', idea(0)), ('개입 1 — 변형', idea(1))], FAM('E1', 'E2'), group=g)
    assert s['resolved'] and s['texts_in_place_of_refs'] == 1, s


@test('add1 mapping')
def solution_the_server_did_not_offer_is_marked(t):
    g = {'groups': [one('개입 0', ['U1'])], 'excluded': [{'ref': 'U2', 'kind': 'insufficient'}, {'ref': 'U3', 'kind': 'constraint_violation'}], 'unassigned': [{'ref': 'U4'}]}
    sols, s = merged_run(t, None, [('개입 0 — 변형', idea(0))] + [('', idea(i)) for i in (1, 2, 3)], FAM('E1', 'E2', 'E3', 'E4'), 4, group=g)
    assert len(sols) == 4 and [(r['offered'], r['server_id']) for r in rc(t, 'sol.jsonl.offered.csv')] == [('1', 'S1-U1'), ('0', ''), ('1', 'S1-U2'), ('0', '')]


@test('5 mapping')
def idea_named_twice_counts_once(t):
    fam = [{'principle': 'p', 'lead': x, 'same': [], 'options': []} for x in ('E1', 'E2')]
    sols, s = merged_run(t, [['U1'], ['U1', 'U2']], [('개입 0 — 변형 0', idea(0)), ('개입 1 — 변형 1', idea(1))], fam)
    assert sorted(x for r in sols for x in r['raw_refs']) == ['U1', 'U2'], [r['raw_refs'] for r in sols]


@test('5 mapping')
def second_review_is_followed(t):
    """Two first reviews and one over their families; the last one has an entry without a name."""
    o = {'S1-TC1~b1': (IDEA, {'ideas': [{'idea': idea(i)} for i in range(3)]}),
         'group-all~g1': (GROUP, {'groups': [{'intervention': '개입 %d' % i, 'causal_path': '경로', 'variants': [{'name': '변형 %d' % i, 'refs': ['U%d' % (i + 1)]}]} for i in range(3)]}),
         'review-all~r1': (GROUP, {'families': [{'principle': '원리 가', 'lead': 'E1', 'same': ['E2'], 'options': []}]}),
         'review-all~r2': (GROUP, {'families': [{'principle': '원리 나', 'lead': 'E1', 'same': [], 'options': []}]}),
         'review-all~r3': (GROUP, {'families': [{'principle': '원리 다', 'lead': 'E1', 'same': ['E2'], 'options': []}]})}
    s = Session(os.path.join(t, 's'))
    s.helper(o)
    e = lambda n, i, name=True, p='': '- ref: E%d\n%s%s  original: %s\n' % (n, '  name: 개입 %d — 변형 %d\n' % (i, i) if name else '', '  principle: %s\n' % p if p else '', idea(i))
    text = {'r1': e(1, 0) + e(2, 1), 'r2': e(1, 2), 'r3': e(1, 0, True, '원리 가') + e(2, 2, False, '원리 나')}
    s.call(s.helpers[0][0], T + 'triz_next', {'run_id': RUN}, 'run_id: %s\n%s' % (RUN, ''.join('## 주문 review-all~%s (%s)\n[entries]\n%s' % (k, GROUP, v) for k, v in text.items())))
    d = s.write()
    out, _, _ = collect(t, d)
    assert run(os.path.join(JUDGE, 'build_refs.py'), d, out, os.path.join(t, 'refs.json'))[0] == 0
    code, log = run(os.path.join(JUDGE, 'extract_solutions.py'), out, os.path.join(t, 'sol.jsonl'), '--refs', os.path.join(t, 'refs.json'))
    assert code == 0, log[-300:]
    with open(os.path.join(t, 'sol.jsonl'), encoding='utf-8') as f:
        sols = [json.loads(x) for x in f]
    assert len(sols) == 1 and sorted(sols[0]['raw_refs']) == ['U1', 'U2', 'U3'], len(sols)


# ------------------------------------------------------------------ section 5: exceptions and statistics
PAIR_RUN = 'ht-20270101-085010-3f8170'


def d_comp(extra=()):
    diff = [{'stage': EXP, 'label': x, 'identical': False, 'reason': 'content differs'} for x in ('S3',) + tuple(extra)]
    return {'replay': {'verdict': 'violation', 'entries': diff + [{'stage': EXP, 'label': 'S1', 'identical': True}], 'orders_of_replayed_stages_outside_list': []},
            'one_local_problem_per_scope': {'verdict': 'violation', 'problems': ['S3: 1 added pairs (S3-IFR1)', '7 orders rest on added pairs'], 'orders_on_added_pairs': ['S3-IFR1-TC1~x'] * 7}}


def q4(t, comp, rid=PAIR_RUN):
    """Q-004 with the known difference in D, and Q-905 without."""
    sols = {('Q-004', 'D'): solutions('Q-004', 'D', 2) + [dict(solutions('Q-004', 'D', 1, 'added', 'S3-IFR1')[0], solution_id='S3-IFR1-U1', title='더한 것', mechanism='더한 원리')]}
    j = Judging(t, ('Q-004', 'Q-905'), comp={('Q-004', 'D'): comp}, rid={('Q-004', 'D'): rid}, sols=sols)
    for q in ('Q-004', 'Q-905'):
        j.judged(q)
    return j, os.path.join(JUDGE, 'exclusions.json')


@test('5 exception')
def exception_covers_one_difference_only(t):
    j, exc = q4(t, d_comp(extra=['S1b']))
    code, log, out = j.analyse('--exclusions', exc)
    assert code == 0, log
    assert j.n(out) == 1, 'a second replay difference in Q-004 D passes under the exception'


@test('5 exception')
def exception_is_bound_to_the_run(t):
    j, exc = q4(t, d_comp(), rid='ht-20270101-999999-ffffff')
    code, log, out = j.analyse('--exclusions', exc)
    assert code == 0 and j.n(out) == 1, 'another run of Q-004 D passes under the exception'


@test('5 exception')
def three_ways_of_counting(t):
    j, exc = q4(t, d_comp())
    code, log, out = j.analyse('--exclusions', exc)
    assert code == 0, log
    sets = {r['set'] for r in rc(out, 'contrasts.csv')}
    assert {'as planned', 'solutions from the added pair left out', 'without Q-004'} <= sets, sets
    mean = {s: float(next(r['mean'] for r in rc(out, 'contrasts.csv') if r['set'] == s and r['contrast'] == 'B-D' and r['measure'] == 'useful_principles')) for s in sets}
    assert mean['as planned'] == -0.5 and mean['solutions from the added pair left out'] == 0 and j.n(out, 'B-D', 'without Q-004') == 1, mean


@test('5 auxiliary statistics')
def overlap_uses_eligible_runs_only(t):
    bad = {('Q-904', 'A_r2'): {'replay': {'verdict': 'violation', 'entries': [{'stage': RED, 'label': 'Q1', 'identical': False, 'reason': 'content differs'}]}}}
    j = Judging(t, comp=bad)
    j.judged('Q-904')
    code, log, out = j.analyse()
    assert code == 0, log
    with open(os.path.join(out, 'overlap.csv'), encoding='utf-8-sig') as f:
        assert not [x for x in f if 'Q-904' in x], 'a void repeat run is in the overlap'
    assert j.n(out) == 1 and j.n(out, 'A-A_r2') == 0
    assert all('A_r2' not in r['runs_included'] for r in rc(out, 'judge_agreement.csv'))


@test('5 held questions')
def question_without_a_condition_is_held(t):
    j = Judging(t, labels=('A', 'A_r2', 'B', 'C', 'BASE'))
    j.judged('Q-904')
    code, log, out = j.analyse()
    assert code == 0 and j.n(out, 'A-BASE') == 0 and 'D' in rc(out, 'held.csv')[0]['reason'], 'a part of the sources gave a result'


@test('5 held questions')
def question_without_the_repeat_stays_ok(t):
    j = Judging(t, labels=('A', 'B', 'C', 'D', 'BASE'))
    j.judged('Q-904')
    code, log, out = j.analyse()
    assert code == 0 and j.n(out) == 1 and j.n(out, 'A-A_r2') == 0, log


@test('add1 parts')
def questions_judged_in_two_folders_join(t):
    for part, q in (('main', 'Q-904'), ('add1', 'Q-905')):
        j = Judging(os.path.join(t, part), (q,))
        j.judged(q)
        e = dict(j.man['questions'][q])
        up = lambda v: {k: '../../' + x for k, x in v.items()}
        e.update({k: up(e[k]) for k in ('solutions', 'runs', 'tokens')}, input='../../input.json', verification='../../verification.csv')
        js(os.path.join(j.work(q), 'manifest.json'), {'questions': {q: e}})
        js(j.m, {'questions': {q: {'work': 'work/' + q}}, 'held': {}, 'notes': {}})
    join = lambda *parts: run(os.path.join(JUDGE, 'join_parts.py'), os.path.join(t, 'all'), *[os.path.join(t, x) for x in parts], '--resamples', 50)
    code, log = join('main', 'add1')
    assert code == 0, log
    assert {r['n'] for r in rc(t, 'all', 'analysis', 'contrasts.csv') if r['contrast'] == 'A-B' and r['measure'] == 'useful_principles'} == {'2'}
    assert join('main', 'main')[0] != 0, 'a question came in twice'


# ------------------------------------------------------------------ build_all: versions
@test('5 hashes')
def build_makes_a_new_version_ok(t):
    lib = os.path.join(t, 'd')
    fam = [{'principle': 'p', 'lead': x, 'same': [], 'options': []} for x in ('E1', 'E2')]
    merged_run(t, [['U1'], ['U2']], [('개입 0 — 변형 0', idea(0)), ('개입 1 — 변형 1', idea(1))], fam)
    head = ['question', 'condition', 'repeat', 'attempt', 'run_id', 'selected', 'eligible', 'reasons', 'server_completion_response']
    rows, att = [], ['name\tquestion\tcondition\trepeat\tattempt\tselected\treplay\tagent\twhy_discarded']
    for n, x in enumerate('ABCD'):
        rid = 'ht-20270101-00000%d-aaaaaa' % n
        f = os.path.join(lib, 'coll', 'Q-904_%s_r1_a1_%s' % (x, rid))
        shutil.copytree(os.path.join(t, 'out0'), f)
        js(os.path.join(f, 'run.json'), {**rj(f, 'run.json'), 'condition': x, 'run_id': rid})
        shutil.copytree(os.path.join(t, 's'), os.path.join(lib, 'sessions', 'n' + x))
        rows.append(['Q-904', x, '1', '1', rid, 'selected', 'yes', '', 'yes'])
        att.append('n%s\tQ-904\t%s\t1\t1\t1\t-\t-\t-' % (x, x))
    rows.append(['Q-904', 'BASE', '1', '1', 'single call', 'selected', 'yes', '', ''])
    table = lambda: put(os.path.join(lib, 'e.csv'), '\n'.join(','.join(r) for r in [head] + rows) + '\n')
    table()
    put(os.path.join(lib, 'a.tsv'), '\n'.join(att) + '\n')
    js(os.path.join(lib, 'in', 'Q904_input.json'), QUESTION)
    b = Judging(os.path.join(t, 'base'))
    os.makedirs(os.path.join(lib, 'baseline', 'solutions'))
    shutil.copyfile(os.path.join(t, 'base', 'sol', 'Q-904_BASE.jsonl'), os.path.join(lib, 'baseline', 'solutions', 'Q-904_BASE.jsonl'))
    shutil.copyfile(os.path.join(t, 'base', 'verification.csv'), os.path.join(lib, 'baseline', 'verification.csv'))
    js(os.path.join(lib, 'set.json'), {'attempts': 'a.tsv', 'eligibility': 'e.csv', 'sessions': 'sessions', 'collected': 'coll', 'inputs': 'in', 'baseline': 'baseline', 'out': 'main', 'prompts': PROMPTS,
                                       'agent': 'j', 'questions': ['Q-904'], 'sources': {'Q-904': ['A', 'A_r2', 'B', 'C', 'D', 'BASE']}, 'optional': ['A_r2']})
    build = lambda: run(os.path.join(JUDGE, 'build_all.py'), os.path.join(lib, 'set.json'))
    w = os.path.join(lib, 'main', 'work', 'Q-904')
    code, log = build()
    assert code == 0 and os.listdir(w) == ['v1'], log
    assert build()[0] == 0 and os.listdir(w) == ['v1'], 'the same inputs made another version'
    js(os.path.join(lib, 'in', 'Q904_input.json'), {**QUESTION, 'fixed': '새 제약'})
    code, log = build()
    assert code == 0 and sorted(os.listdir(w)) == ['v1', 'v2'], log
    p = glob.glob(os.path.join(w, 'v2', 'judge', '*.md'))[0]
    with open(p, 'a', encoding='utf-8') as f:
        f.write('x')
    assert build()[0] == 3, 'a changed batch file was accepted'
    rows[3][6], rows[3][7] = 'no', 'replay (x)'
    table()
    code, log = build()
    assert 'held' in log and rc(lib, 'main', 'held.csv')[0]['question'] == 'Q-904', log


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parts = sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] in ('v2', 'before') else sys.argv[1:]
    good = bad = 0
    for name, where, f in TESTS:
        if parts and not any(x in name for x in parts) or OLD and name.endswith('_ok'):
            continue
        t = tempfile.mkdtemp(prefix='abtest_')
        try:
            f(t)
            res, why = 'pass', ''
        except AssertionError as e:
            res, why = 'FAIL', str(e).strip().split('\n')[-1][:150]
        except Exception as e:
            res, why = 'FAIL', '%s: %s' % (type(e).__name__, str(e)[:120])
            if not OLD:
                traceback.print_exc()
        finally:
            shutil.rmtree(t, ignore_errors=True)
        want = 'FAIL' if OLD else 'pass'
        good, bad = good + (res == want), bad + (res != want)
        why = re.sub(r'[A-Za-z]:[\\/]\S+', '<path>', why)
        print('%s  %-24s %s%s' % (res, where, name, '  (%s)' % why if why else ''), flush=True)
    print('%s: %d as expected, %d not' % ('before' if OLD else 'v2', good, bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
