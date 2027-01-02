"""End-to-end check on the real extracted items with SYNTHETIC verdicts. No model is called.
usage: python -I selftest.py <items dir> <contexts.json> <selftest dir> [--stage <stage jsonl>]
"""
import collections
import json
import os
import shutil
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ma_common as C

items_dir, ctx, out = sys.argv[1:4]
extra = sys.argv[4:]
if os.path.isdir(out):
    shutil.rmtree(out)
os.makedirs(out)
done = []


def check(name, ok):
    done.append((name, bool(ok)))
    print('ok  ' if ok else 'FAIL', name)


def run(script, *a):
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, script), *a], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode:
        raise SystemExit(script + ' failed\n' + r.stdout + r.stderr)
    return r.stdout


p = lambda *a: os.path.join(out, *a)
# known values
lo, hi = C.wilson(8, 10)
check('Wilson interval of 8/10 is 0.490-0.943', abs(lo - .4902) < 5e-4 and abs(hi - .9433) < 5e-4)
counts = [[0, 0, 0, 0, 14], [0, 2, 6, 4, 2], [0, 0, 3, 5, 6], [0, 3, 9, 2, 0], [2, 2, 8, 1, 1], [7, 7, 0, 0, 0], [3, 2, 6, 3, 0], [2, 5, 3, 2, 2], [6, 5, 2, 1, 0], [0, 2, 2, 3, 7]]
check("Fleiss' kappa of the standard 10 x 14 example is 0.210", abs(C.fleiss([[c for c, n in enumerate(r) for _ in range(n)] for r in counts])[0] - .210) < 1e-3)

run('sample_items.py', items_dir, p('sample'), *extra)
run('make_batches.py', p('sample', 'sample.jsonl'), ctx, p('judging'))
first = C.sha(p('judging', 'manifest.json'))
run('sample_items.py', items_dir, p('sample'), *extra)
run('make_batches.py', p('sample', 'sample.jsonl'), ctx, p('judging'))
check('a second run gives the same sample and batches', first == C.sha(p('judging', 'manifest.json')))
sample = {x['id']: x for x in C.read_jsonl(p('sample', 'sample.jsonl'))}
keys = C.read_jsonl(p('judging', 'key_map.jsonl'))
check('every sampled item is in each of the three rounds once', collections.Counter((k['id'], k['round']) for k in keys) == collections.Counter((i, r) for i in sample if C.criteria_of(sample[i]) for r in (1, 2, 3)))
check('keys are never reused across rounds', len({(k['key'], k['round']) for k in keys}) == len(keys))
man = json.load(open(p('judging', 'manifest.json'), encoding='utf-8'))
check('no batch is larger than %d' % C.MAX_BATCH, max(b['n'] for b in man['batches']) <= C.MAX_BATCH)

# synthetic truth: 80% positive, one vote in ten is noise; MA-06 truth depends on the display place, so that the AUC is known to be high
truth = {}
for id_, it in sample.items():
    r = C.rng('synthetic', id_)
    for c, scale in C.criteria_of(it).items():
        v = it['meta'].get('lane') or 'eng' if c == 'lane' else scale[-1] if r.random() < .8 else r.choice(scale[:-1])
        if it['type'] == 'solution':
            v = 1 if c != 'M' else (2 if it['meta']['place'] < 5 else 0)
        truth[(id_, c)] = v
where = collections.defaultdict(dict)
for k in keys:
    where[k['batch_id']][k['key']] = k
os.makedirs(p('verdicts_synthetic'))
bids = [b['batch_id'] for b in man['batches']]
by_mod = {m: [b for b in bids if b[3:8] == m] for m in ('MA-02', 'MA-04', 'MA-05')}
broken, absent, holey = by_mod['MA-02'][0], by_mod['MA-04'][0], by_mod['MA-05'][0]
for bid in bids:
    vs = []
    for key, k in where[bid].items():
        it = sample[k['id']]
        v = {'key': key, 'note': 'SYNTHETIC'}
        for c, scale in C.criteria_of(it).items():
            r = C.rng('noise', k['round'], k['id'], c)
            v[c] = r.choice(scale) if it['type'] != 'solution' and c != 'lane' and r.random() < .1 else truth[(k['id'], c)]
        vs.append(v)
    if bid == holey:
        vs[0] = {**vs[0], next(iter(C.criteria_of(sample[where[bid][vs[0]['key']]['id']]))): 9}
        vs = vs[:-1] + [{'key': 'kzzzzzz'}]
    text = json.dumps({'batch_id': bid, 'synthetic': True, 'verdicts': vs}, ensure_ascii=False)
    if bid == absent:
        continue
    if bid == broken:
        text = text[:len(text) // 2]
    os.makedirs(p('verdicts_synthetic', 'round' + bid[1]), exist_ok=True)
    with open(p('verdicts_synthetic', 'round' + bid[1], bid + '.json'), 'w', encoding='utf-8') as f:
        f.write(text)
print(run('merge_verdicts.py', p('judging'), p('verdicts_synthetic'), p('sample', 'sample.jsonl'), p('merged')).strip())
with open(p('merged', 'problems.csv'), encoding='utf-8-sig') as f:
    text = f.read()
check('broken, absent and incomplete answers are all reported', all(x in text for x in ('unreadable', 'no answer file', 'unknown key', 'missing item', 'missing or invalid value')))
merged = {r['id']: r for r in C.read_jsonl(p('merged', 'merged.jsonl'))}
check('with three damaged answers every graded criterion still has a result, and a name without a majority is flagged',
      all(v is not None or (c in ('level', 'lane') and r['flags'].get(c) == 'no majority') for r in merged.values() for c, v in r['verdict'].items()))
same = [r['verdict'][c] == truth[(i, c)] for i, r in merged.items() for c in r['verdict']]
check('majority recovers at least 97%% of the synthetic truth (%.1f%%)' % (100 * sum(same) / len(same)), sum(same) / len(same) >= .97)
print(run('analyze.py', p('sample', 'sample.jsonl'), p('merged', 'merged.jsonl'), p('merged', 'reliability.csv'), p('results'), '--synthetic').strip())
import csv
load = lambda f: list(csv.DictReader(open(p('results', f), encoding='utf-8-sig')))
prec, rank = load('precision.csv'), {r['measure']: r for r in load('ranking_summary.csv')}
n_kind = collections.Counter((x['group'], x['kind']) for x in sample.values())
check('n plus no-result equals the sample in every row', all(int(r['n']) + int(r['no_result']) == n_kind[(r['group'], r['kind'])] for r in prec))
lane = [r for r in prec if r['outcome'] == 'lane = judge']
check('lane agreement is 100% where the synthetic judge copies the system', all(float(r['precision_pct']) == 100 for r in lane))
check('AUC is 1 when usefulness falls with the display place', float(rank['AUC of display order inside a problem']['value']) == 1)
base = [(x['meta']['place'] < 5, x['frame_q'] / x['sample_q']) for x in sample.values() if x['type'] == 'solution']
want = 100 * sum(u * w for u, w in base) / sum(w for _, w in base)
check('weighted useful share equals the synthetic truth', abs(float(rank['useful share, all final solutions (weighted)']['value']) - want) < .06)
mat = load('matrices.csv')
total = lambda t, g: sum(int(r['n']) for r in mat if r['table'] == t and r['group'] == g and r['column'] == '합계')
check('matrix totals equal the sample', all(total(t, g) == sum(n_kind[(g, k)] for k in ks) for g in ('regular', 'exception') for t, ks in
      (('ma01_lane', ['problem']), ('ma01_pairs', ['problem_pair']), ('ma02_level', ['scope_label']), ('ma02_scope', ['scope_label']), ('ma03_pairs', ['additional_vs_original', 'same_row_control']),
       ('ma04_merge', ['other_version', 'nearest_neighbour', 'random_control']), ('ma05_case', ['case']), ('ma05_effect', ['effect']))) and total('ma06_selection', 'regular') == 400)
run('latex_tables.py', p('layout'))


def sound(path):
    s = open(path, encoding='utf-8').read()
    rows = [x for x in s.split('\n') if x.endswith('\\\\')]
    width = sum(c in 'lcr' for c in s.split('{', 2)[2].split('}', 1)[0])
    return s.count('{') == s.count('}') and len(rows) >= 2 and all(r.count('&') == width - 1 for r in rows) and '$' not in s and s.count('%') == s.count('\\%')


names = [sorted(f for f in os.listdir(d)) for d in (p('results', 'tables'), p('layout'))]
check('every LaTeX table is well formed, and the layout has the same files', [f for f in names[0] if not f.endswith('_stage.tex')] == names[1] and all(sound(os.path.join(d, f)) for d, fs in zip((p('results', 'tables'), p('layout')), names) for f in fs))
C.write_csv(p('low.csv'), [{**r, 'low_agreement': 'yes' if r['criterion'] == 'same' else ''} for r in csv.DictReader(open(p('merged', 'reliability.csv'), encoding='utf-8-sig'))])
run('analyze.py', p('sample', 'sample.jsonl'), p('merged', 'merged.jsonl'), p('low.csv'), p('results_low'), '--synthetic')
dag = {f for f in names[0] if 'dagger' in open(p('results_low', 'tables', f), encoding='utf-8').read()}
check('a criterion below the kappa floor is marked in each table that uses it and in no other', dag == {f for f in names[0] if f.startswith('ma04')})
shutil.rmtree(p('results_low'))
# the task checker
run('make_tasks.py', p('judging'))
tasks = [x.split('\t') for x in open(p('judging', 'round1_tasks.tsv'), encoding='utf-8').read().split('\n')[1:] if x]
json.dump({'batch_id': tasks[0][0], 'verdicts': []}, open(tasks[0][2], 'w', encoding='utf-8'))
open(tasks[1][2], 'w').write('{"batch_id": ')
said = run('check_verdicts.py', p('judging', 'round1_tasks.tsv'), '--set-aside')
check('the task list names every batch file, and the checker finds missing and unreadable answers', all(os.path.exists(t[1]) for t in tasks) and 'verdict files: 1 of %d' % len(tasks) in said
      and 'unreadable (1): ' + tasks[1][0] in said and os.path.exists(tasks[1][2] + '.unreadable'))
for r in (1, 2, 3):
    os.remove(p('judging', 'round%d_tasks.tsv' % r))
    os.remove(p('judging', 'leader_round%d.txt' % r))
# one rule for the check and for the merge: eight answers with a wrong form, each refused by both
tasks = [[x['batch_id'], '', p('form', 'round' + x['batch_id'][1], x['batch_id'] + '.json')] for x in man['batches'][:9]]
body = lambda b, **more: json.dumps({'batch_id': b, 'verdicts': [], **more})
bad = [lambda b: 'text ' + body(b), lambda b: body(b) + ' text', lambda b: '```json\n' + body(b) + '\n```', lambda b: json.dumps({'verdicts': []}), lambda b: body('R9-MA-01-001'),
       lambda b: json.dumps([json.loads(body(b))]), lambda b: json.dumps({'batch_id': b, 'verdicts': {}}), lambda b: body(b)[:-3], body]
os.makedirs(p('form', 'round1'))
for (b, _, path), make in zip(tasks, bad):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(make(b))
with open(p('judging', 'form_tasks.tsv'), 'w', encoding='utf-8') as f:
    f.write('batch_id\tbatch_path\tverdict_path\n' + ''.join('\t'.join(t) + '\n' for t in tasks))
said = run('check_verdicts.py', p('judging', 'form_tasks.tsv'))
run('merge_verdicts.py', p('judging'), p('form'), p('sample', 'sample.jsonl'), p('form', 'merged'))
with open(p('form', 'merged', 'problems.csv'), encoding='utf-8-sig') as f:
    refused = {r['batch_id'] for r in csv.DictReader(f) if r['problem'] in ('unreadable', 'answer of another batch')}
check('eight answers of a wrong form are refused by the check and by the merge alike', 'verdict files: 1 of 9' in said and 'unreadable (8)' in said and refused == {t[0] for t in tasks[:8]})
os.remove(p('judging', 'form_tasks.tsv'))
man_path = p('judging', 'key_map.jsonl')
saved = open(man_path, encoding='utf-8').read()
open(man_path, 'w', encoding='utf-8', newline='\n').write(saved + '\n')
stopped = [subprocess.run([sys.executable, '-I', os.path.join(HERE, a), *b], capture_output=True).returncode for a, b in
           (('merge_verdicts.py', (p('judging'), p('form'), p('sample', 'sample.jsonl'), p('form', 'merged'))), ('check_verdicts.py', (p('judging', 'round2_tasks.tsv'),)))]
open(man_path, 'w', encoding='utf-8', newline='\n').write(saved)
check('a key map that differs from the manifest stops the check and the merge', all(stopped))

# stage records: a made-up run with a parent that does not exist, a resource that is not in the list, and one IFR text in two scopes
q0 = sorted(json.load(open(ctx, encoding='utf-8')))[0]
fold = p('mock', q0 + '_A')
os.makedirs(os.path.join(fold, 'answers'))
res = lambda i, up, d: {'resource_id': i, 'parent_id': up, 'depth': d, 'name': 'name ' + i, 'basis': 'stated'}
sc = lambda n, prob, ids: {'scope_level': 'SUB', 'scope_definition': 'scope ' + n, 'operative_zone': '', 'ifr': 'the same ideal', 'key_problem': prob, 'resource_ids': ids}
first = {'resource_catalog': [res('R1', '', 0), res('R2', 'R1', 1), res('R3', 'R2', 2), res('R4', 'R99', 2)],
         'problem_sets': [{'is_original': True, 'target': 't', 'key_problem': 'k', 'ifr': 'i', 'scopes': [sc('one', 'first', ['R3']), sc('two', 'second', ['R4', 'R98'])]}]}
local = lambda i, prob: {'scope_id': i, 'resource_mappings': [], 'local_problems': [{'local_problem_id': i + '-IFR0', 'is_original_ifr': True, 'key_problem': prob, 'ifr': 'the same ideal', 'mapping_ids': []},
                                                                                    {'local_problem_id': i + '-IFR1', 'key_problem': 'more', 'ifr': 'other', 'mapping_ids': []}]}
for name, d in (('P1~a', first), ('S1~b', local('S1', 'first')), ('S2~c', local('S2', 'second'))):
    C.write_json(os.path.join(fold, 'answers', name + '.json'), d)
C.write_csv(os.path.join(fold, 'orders.csv'), [{'order_id': n, 'stage': s, 'outcome': 'accepted'} for n, s in (('P1~a', '자원과 범위 분석'), ('S1~b', '문제 확장 분석'), ('S2~c', '문제 확장 분석'))])
run('extract_stage_records.py', ctx, p('mock', 'items', 'MA-stage.jsonl'), fold)
got = {x['id'].split('|')[0] + '|' + x['id'].split('|')[2]: x for x in C.read_jsonl(p('mock', 'items', 'MA-stage.jsonl'))}
check('an IFR text that stands in two scopes keeps its own scope', [got['local_record|S%d/0' % i]['payload']['scope'] for i in (1, 2)] == ['scope one', 'scope two'])
stage = [{**x, 'group': 'stage', 'frame_q': 1, 'sample_q': 1} for x in got.values()]
C.write_jsonl(p('mock', 'sample.jsonl'), stage)
C.write_jsonl(p('mock', 'merged.jsonl'), [{'id': x['id'], 'verdict': {c: s[-1] for c, s in C.criteria_of(x).items()}} for x in stage])
C.write_csv(p('mock', 'reliability.csv'), [{'group': '', 'type': '', 'criterion': '', 'low_agreement': ''}])
run('analyze.py', p('mock', 'sample.jsonl'), p('mock', 'merged.jsonl'), p('mock', 'reliability.csv'), p('mock', 'results'), '--synthetic')
with open(p('mock', 'results', 'precision.csv'), encoding='utf-8-sig') as f:
    mock = {(r['kind'], r['outcome']): (int(r['yes']), int(r['n'])) for r in csv.DictReader(f)}
check('a parent or a resource that does not exist counts as wrong, a root does not', mock[('depth_0', 'all right')] == (1, 1) and mock[('depth_1', 'parent right')] == (1, 1) and mock[('depth_2', 'parent right')] == (1, 2)
      and mock[('depth_2', 'all right')] == (1, 2) and mock[('scope_link', 'resource belongs to scope')] == (2, 3) and ('depth_0', 'parent right') not in mock)
made = os.listdir(p('mock', 'results', 'tables'))
check('stage-only input gives stage tables and no others', len(made) >= 8 and all(f.endswith('_stage.tex') for f in made) and all(sound(p('mock', 'results', 'tables', f)) for f in made))
for d in ('mock', 'form'):
    shutil.rmtree(p(d))
# the synthetic batches repeat the real ones and are large
shutil.rmtree(p('judging', 'batches'))
os.remove(p('sample', 'sample.jsonl'))
C.write_json(p('selftest_result.json'), {'synthetic': True, 'passed': sum(ok for _, ok in done), 'checks': [{'name': n, 'ok': ok} for n, ok in done]})
with open(p('SYNTHETIC_README.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# 합성 판정으로 한 자체 점검\n\n이 폴더의 판정은 모두 난수로 만든 것이다. 결과로 인용하지 않는다.\n\n' + '\n'.join('- %s %s' % ('통과' if ok else '실패', n) for n, ok in done) + '\n')
print('%d of %d checks passed' % (sum(ok for _, ok in done), len(done)))
sys.exit(0 if all(ok for _, ok in done) else 1)
