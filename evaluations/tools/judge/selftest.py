"""End-to-end test with SYNTHETIC verdicts. Nothing here is a judgement of any solution.

usage: python -I selftest.py <out dir> <label>=<solutions.jsonl>... [--run-dir <label>=<collected run dir>]...

Labels are A, A_r2, B, C, D; only real records are read, and labels that are not given are
filled with random subsets of the given ones. Five further questions (SYN-2 ... SYN-6) are made
the same way, so that the statistics run with six questions. The answers of the single call are
written by this script in several heading styles and split by extract_baseline.py.
"""
import glob
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, HERE)
from judge_lib import *  # noqa
import check_verdicts
import extract_baseline
import make_batches
import merge_verdicts
import stats

MARK = 'SYNTHETIC'


def tool(name, *args, expect=0):
    p = subprocess.run([sys.executable, '-I', os.path.join(HERE, name)] + list(args), capture_output=True, text=True, encoding='utf-8')
    if p.returncode != expect:
        sys.exit('%s ended with %d\n%s\n%s' % (name, p.returncode, p.stdout, p.stderr))
    return p.stdout


def near(a, b, tol=5e-4):
    return abs(a - b) <= tol


def unit_checks():
    c = collections.Counter
    # the worked example of Fleiss' kappa with 14 raters, 10 subjects, 5 categories (kappa 0.210)
    t = [[0, 0, 0, 0, 14], [0, 2, 6, 4, 2], [0, 0, 3, 5, 6], [0, 3, 9, 2, 0], [2, 2, 8, 1, 1], [7, 7, 0, 0, 0],
         [3, 2, 6, 3, 0], [2, 5, 3, 2, 2], [6, 5, 2, 1, 0], [0, 2, 2, 3, 7]]
    assert near(stats.fleiss([c({i: v for i, v in enumerate(r) if v}) for r in t])['kappa'], 0.210)
    assert stats.sign_test([1, 2, 3, 1, 1, 4]) == 0.03125 and stats.sign_test([0, 0]) is None
    assert stats.sign_flip([1, 2, 3, 1, 1, 4]) == 0.03125 and stats.sign_flip([1, -1]) == 1.0
    assert near(stats.chapman(10, 15, 5)[0], 28.3333)
    assert stats.bootstrap([1, 2]) is None and stats.bootstrap([2, 2, 2]) == (2, 2)
    assert near(stats.correlation([1, 2, 3, 4], [0, 0, 1, 1]), 0.8944)
    p = {'a': 1, 'b': 1, 'c': 2, 'd': 2}
    assert stats.rand_index(p, p, list(p)) == 1.0 and near(stats.rand_index(p, {'a': 1, 'b': 2, 'c': 1, 'd': 2}, list(p)), -0.5)
    m = merge_verdicts.majority
    assert (m([1, 1, 0]), m([0, 1, 2]), m([1, 2, None]), m([2, None, None]), m([0, 1, None])) == (1, 1, 1, None, 0)
    r = check_verdicts.parse_reply
    assert r('답입니다.\n```json\n{"a":1}\n```') == {'a': 1} and r('말 {"a":1} 끝') == {'a': 1} and r('{"a":') is None
    s = make_batches.scrub('문(ENV-S1-R44)과 창(ENV-S1-R41 햇빛 제약: 낮), 커튼(신규 자원 제안: 가림막), **빛**')
    assert 'ENV' not in s and '신규' not in s and '(가림막)' in s and '햇빛 제약' in s, s
    assert make_batches.cut('가나다라마바사. ' * 20, 50)[1] and len(make_batches.cut('가' * 900, 450)[0]) <= 452


STYLES = {  # answer shapes the splitter must read: (opening line, four field lines)
    'heading': ('## {n}. {t}', ['**(1) 이름:** {t}', '**(2) 작동 원리:** {m}', '**(3) 구현 방법:** {i}', '**(4) 제약 준수:** 없음']),
    'noun': ('### 방안 {n}: {t}', ['- **작동 원리**: {m}', '- **구현 방법**: {i}', '- **제약을 지키는 방법**: 해당 없음']),
    'bold': ('**{n}. {t}**', ['', '작동 원리: {m}', '', '구현 방법:', '- {i}', '- 점검한다.', '제약: 없음']),
    'plain': ('{n}. {t}', ['   - 이름: {t}', '   - 작동 원리: {m}', '   - 구현: {i}', '   - 제약 준수 방법: 없음']),
    'name_label': ('(1) 이름: {t}', ['(2) 작동 원리: {m}', '(3) 구현 방법: {i}', '(4) 제약: 없음', '']),
    'headed fields': ('## 방안 {n}. {t}', ['### 작동 원리', '{m}', '### 구현 방법', '1. {i}', '2. 시험한다.', '### 제약 준수', '없음'])}


def main():
    args, sol, dirs = sys.argv[1:], {}, {}
    if len(args) < 2:
        sys.exit(__doc__)
    out = args.pop(0)
    while args:
        x = args.pop(0)
        target = dirs if x == '--run-dir' else sol
        k, _, v = (args.pop(0) if x == '--run-dir' else x).partition('=')
        target[k] = os.path.abspath(v)
    unit_checks()
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            sys.exit('the output folder exists and was not made by this test')
        shutil.rmtree(out)
    write_text(os.path.join(out, MARK), 'Everything in this folder rests on synthetic verdicts.\n')
    rng = random.Random('selftest')
    real = {k: read_jsonl(v) for k, v in sol.items()}
    first = next(iter(real.values()))
    q0 = first[0]['question']
    questions = [q0] + ['SYN-%d' % i for i in range(2, 7)]

    # single-call answers in six styles -> transcripts -> splitter
    everything = [r for rs in real.values() for r in rs if r['mechanism']]
    planted = {}
    for q, (style, (head, body)) in zip(questions, STYLES.items()):
        code = q if q.startswith('Q-') else 'Q-9%02d' % int(q[4:])
        pick = rng.sample(everything, 8)
        planted[code] = len(pick)
        text = '' if style == 'name_label' else '# 해결 방안\n\n'
        for n, r in enumerate(pick, 1):
            f = {'n': n, 't': r['title'][:40], 'm': r['mechanism'], 'i': make_batches.scrub(r['implementation'])[:200]}
            text += '\n'.join([head] + body).format(**f) + '\n\n'
        rows = [{'type': 'user', 'message': {'role': 'user', 'content': '%s.txt' % code}},
                {'type': 'assistant', 'message': {'id': 'm1', 'model': 'claude-haiku-4-5-20251001', 'stop_reason': 'end_turn',
                                                  'usage': {'output_tokens': 4000}, 'content': [{'type': 'text', 'text': text}]}}]
        write_jsonl(os.path.join(out, 'baseline_session', 'subagents', 'agent-%s.jsonl' % code), rows)
    write_jsonl(os.path.join(out, 'baseline_session', 'subagents', 'agent-bad.jsonl'), [
        {'type': 'user', 'message': {'content': 'Q-999.txt'}},
        {'type': 'assistant', 'message': {'id': 'm1', 'model': 'claude-haiku-4-5-20251001', 'content': [{'type': 'text', 'text': '제목 없이 이어 쓴 답.'}]}}])
    log = tool('extract_baseline.py', os.path.join(out, 'baseline_session'), os.path.join(out, 'baseline'))
    got = {r['question']: r for r in read_csv(os.path.join(out, 'baseline', 'answers.csv'))}
    for code, n in planted.items():
        assert int(got[code]['solutions']) == n and not got[code]['problems'], (code, got[code])
    assert 'NOT SPLIT' in got['Q-999']['problems']

    # solution files and manifest
    man = {'synthetic': True, 'questions': {}, 'baseline_answers': 'baseline/answers.csv'}
    for q in questions:
        entry = {'input': 'input.json', 'solutions': {}, 'runs': {}}
        for label in RUN_ORDER[:-1]:
            if q == q0 and label in real:
                rs = real[label]
            else:
                rs = real.get(label) or real[rng.choice(sorted(real))]
                rs = rng.sample(rs, max(3, int(len(rs) * rng.uniform(.5, .95))))
            rows = [{**r, 'question': q, 'run': label} for r in rs]
            entry['solutions'][label] = 'solutions/%s_%s.jsonl' % (q, label)
            write_jsonl(os.path.join(out, 'solutions', '%s_%s.jsonl' % (q, label)), rows)
            fake = os.path.join(out, 'runs', '%s_%s' % (q, label))
            if q == q0 and label in dirs:
                entry['runs'][label] = os.path.relpath(dirs[label], os.path.abspath(out)).replace('\\', '/')
            else:
                write_json(os.path.join(fake, 'run.json'), {'synthetic': True, 'output_tokens_total': rng.randint(900000, 1400000),
                                                            'looks_complete': True, 'models': {'only_expected_model': True}})
                write_json(os.path.join(fake, 'compliance.json'), {'synthetic': True, 'replay': {'verdict': 'pass'}})
                entry['runs'][label] = 'runs/%s_%s' % (q, label)
            write_json(os.path.join(fake, 'tokens.json'), {'without_redefinition': 800000, 'without_redefinition_and_analysis': 700000})
            entry.setdefault('tokens', {})[label] = 'runs/%s_%s/tokens.json' % (q, label)
        code = q if q.startswith('Q-') else 'Q-9%02d' % int(q[4:])
        rows = [{**r, 'question': q} for r in read_jsonl(os.path.join(out, 'baseline', code + '_BASE.jsonl'))]
        write_jsonl(os.path.join(out, 'solutions', q + '_BASE.jsonl'), rows)
        entry['solutions']['BASE'] = 'solutions/%s_BASE.jsonl' % q
        man['questions'][q] = entry
    rows = read_csv(os.path.join(out, 'baseline', 'answers.csv'))
    for r in rows:
        if r['question'].startswith('Q-9') and r['question'] != q0:
            r['question'] = 'SYN-%d' % int(r['question'][3:])
    write_csv(os.path.join(out, 'baseline', 'answers.csv'), rows)
    write_json(os.path.join(out, 'input.json'), {'question': '시험용 문제 글. 동력의 70–80%를 쓴다.', 'fixed': '첫째 제약\n둘째 제약'})
    mpath = os.path.join(out, 'manifest.json')
    write_json(mpath, man)

    # planted truth: usefulness and principle are functions of the displayed text
    h = lambda s, n: int(hashlib.sha256(s.encode()).hexdigest(), 16) % n

    def truth(s):
        x = s['name'] + s['mechanism']
        return {'G': int(h('g' + x, 10) > 0), 'C': int(h('c' + x, 12) > 0), 'M': min(2, h('m' + x, 5))}

    for noise in (0.0, 0.12):
        root = os.path.join(out, 'work_noise%d' % round(noise * 100))
        for q in questions:
            work = os.path.join(root, q)
            log = tool('make_batches.py', mpath, q, work)
            shown, plan = read_json(os.path.join(work, 'private', 'shown.json')), read_json(os.path.join(work, 'private', 'batches.json'))
            for b in plan['batches']:
                assert len(b['keys']) <= 25
                with open(os.path.join(work, 'judge', b['batch'] + '.md'), encoding='utf-8') as f:
                    text = f.read()
                assert not re.search(r'ENV-|S\d+-U\d|Haiku|조건 [ABCD]|BASE|A_r2|round|회차', text), 'a source mark is left in ' + b['batch']
                vs = []
                for k in b['keys']:
                    v = truth(shown[k])
                    for c, top in (('G', 1), ('C', 1), ('M', 2)):
                        if rng.random() < noise:
                            v[c] = rng.randint(0, top)
                    vs.append({'key': k, **v, 'G_reason': MARK, 'C_reason': MARK, 'M_reason': MARK})
                body = json.dumps({'batch': b['batch'], 'verdicts': vs}, ensure_ascii=False)
                p = os.path.join(work, 'verdicts', b['batch'])
                if noise and b is plan['batches'][0]:  # one cut reply, repaired by asking again
                    write_text(p + '.json', body[:len(body) // 2])
                    tool('merge_verdicts.py', mpath, q, work, expect=2)
                    write_text(p + '.retry1.json', '```json\n' + body + '\n```')
                else:
                    write_text(p + '.json', body)
            tool('merge_verdicts.py', mpath, q, work)
            principle = lambda s: 'P%d' % h(squash(s['mechanism'])[:30], 40)
            for g in read_json(os.path.join(work, 'private', 'group_batches.json'))['batches']:
                groups = collections.defaultdict(list)
                for k in g['keys']:
                    groups[principle(shown[k]) if rng.random() >= noise / 2 else 'P%d' % rng.randrange(40)].append(k)
                write_json(os.path.join(work, 'groups', g['batch'] + '.json'), {
                    'batch': g['batch'], 'groups': [{'principle': MARK + ' ' + n, 'keys': k} for n, k in sorted(groups.items())]})
        res = os.path.join(out, 'analysis_noise%d' % round(noise * 100))
        log = tool('analyze.py', mpath, root, res)
        print('noise %.2f: %s' % (noise, log.strip()))
        if not noise:  # the tables must give back the planted counts
            runs = {(r['question'], r['run']): r for r in read_csv(os.path.join(res, 'runs.csv'))}
            want = collections.defaultdict(set)  # also used by the exclusion test
            for q in questions:
                work = os.path.join(root, q)
                shown = read_json(os.path.join(work, 'private', 'shown.json'))
                for m in read_csv(os.path.join(work, 'private', 'key_map.csv')):
                    want[(q, m['run'])]
                    if truth(shown[m['key']]) == {'G': 1, 'C': 1, 'M': 2}:
                        want[(q, m['run'])].add(principle(shown[m['key']]))
            assert set(runs) == set(want)
            for k, s in want.items():
                assert int(runs[k]['useful_principles']) == len(s), (k, len(s), runs[k])
            con = {(r['set'], r['measure'], r['contrast']): r for r in read_csv(os.path.join(res, 'contrasts.csv'))}
            d = [len(want[(q, 'A')]) - len(want[(q, 'B')]) for q in questions]
            r = con[('all usable runs', 'useful_principles', 'A-B')]
            assert int(r['n']) == 6 and near(float(r['mean']), sum(d) / 6)
            assert near(float(r['p_sign_flip']), stats.sign_flip(d)) and int(r['up']) == sum(x > 0 for x in d)
            d = [len(want[(q, 'A')]) - len(want[(q, 'B')]) - len(want[(q, 'C')]) + len(want[(q, 'D')]) for q in questions]
            assert near(float(con[('all usable runs', 'useful_principles', '(A-B)-(C-D)')]['mean']), sum(d) / 6)
            for r in read_csv(os.path.join(res, 'overlap.csv')):
                x, y = want[(r['question'], 'A')], want[(r['question'], 'A_r2')]
                assert int(r['shared']) == len(x & y) and near(float(r['jaccard']), len(x & y) / len(x | y))
            assert all(near(float(r['fleiss_kappa']), 1) for r in read_csv(os.path.join(res, 'judge_agreement.csv')))
    # a run whose replay differs is left out, and so is a question that lost a grouping reply
    bad = os.path.join(out, 'runs', 'SYN-3_B', 'compliance.json')
    write_json(bad, {'synthetic': True, 'replay': {'verdict': 'violation'}})
    for f in glob.glob(os.path.join(out, 'work_noise0', 'SYN-4', 'groups', '*.json')):
        os.rename(f, f + '.away')
    tool('analyze.py', mpath, os.path.join(out, 'work_noise0'), os.path.join(out, 'analysis_exclusions'))
    n = {r['contrast']: int(r['n']) for r in read_csv(os.path.join(out, 'analysis_exclusions', 'contrasts.csv'))
         if r['measure'] == 'useful_principles' and r['set'] == 'all usable runs'}
    assert n['A-B'] == n['A-C'] == n['(A-B)-(C-D)'] == 4 and n['A-A_r2'] == n['A-BASE'] == 5, n
    write_json(bad, {'synthetic': True, 'replay': {'verdict': 'pass'}})
    for f in glob.glob(os.path.join(out, 'work_noise0', 'SYN-4', 'groups', '*.away')):
        os.rename(f, f[:-5])
    # the exclusion list keeps the run, drops solutions that rest on the named rows only, and shows both counts
    drop = next(r for r in read_jsonl(os.path.join(out, 'solutions', q0 + '_A.jsonl')) if len(r['rows']) == 1)['rows'][0]['row']
    write_json(bad, {'synthetic': True, 'replay': {'verdict': 'violation'}})
    write_json(os.path.join(out, 'exclusions.json'), {'entries': [
        {'question': q0, 'condition': 'A', 'local_problem_id': drop},
        {'question': 'SYN-3', 'condition': 'B', 'local_problem_id': 'S99-IFR9', 'accepted_checks': ['replay']}]})
    res = os.path.join(out, 'analysis_exclusions')
    tool('analyze.py', mpath, os.path.join(out, 'work_noise0'), res, '--exclusions', os.path.join(out, 'exclusions.json'), '--layout-questions', 'Q-001,Q-004')
    write_json(bad, {'synthetic': True, 'replay': {'verdict': 'pass'}})
    n = [r for r in read_csv(os.path.join(res, 'contrasts.csv')) if r['contrast'] == 'A-B' and r['measure'] == 'useful_principles']
    assert int(n[0]['n']) == 6, 'an accepted check must not void the run'
    x = {r['question']: r for r in read_csv(os.path.join(res, 'exclusions.csv'))}
    alone = sum({y['row'] for y in r['rows']} == {drop} for r in read_jsonl(os.path.join(out, 'solutions', q0 + '_A.jsonl')))
    assert int(x[q0]['excluded']) == alone > 0 and int(x['SYN-3']['excluded']) == 0
    r = {(r['question'], r['run']): r for r in read_csv(os.path.join(res, 'runs.csv'))}[(q0, 'A')]
    assert int(r['useful_principles_before_exclusion']) == len(want[(q0, 'A')]) >= int(r['useful_principles'])
    for sub in ('', 'layout'):
        assert len(glob.glob(os.path.join(res, 'tables', sub, '*.tex'))) == len(glob.glob(os.path.join(res, 'tables', sub, '*.csv'))) == 7
    # the same seed gives the same batches
    again = os.path.join(out, 'again')
    tool('make_batches.py', mpath, q0, again)
    a, b = (read_json(os.path.join(x, 'private', 'batches.json')) for x in (again, os.path.join(out, 'work_noise0', q0)))
    assert a == b
    tool('make_batches.py', mpath, q0, os.path.join(out, 'again_versions'), '--unit', 'version')
    shutil.rmtree(again)
    print('self-test passed (all verdicts synthetic)')


if __name__ == '__main__':
    main()
