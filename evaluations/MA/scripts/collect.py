"""Put the output of run_all.sh into the layout of evaluations/MA (merged/, verdict_tables/, results/).
usage: python -I collect.py <judging dir> <sample.jsonl> <work dir> <out dir>
"""
import csv
import json
import os
import shutil
import sys
jd, sample, work, out = sys.argv[1:5]
W = lambda *p: os.path.join(work, *p)
O = lambda *p: os.path.join(out, *p)
DROPPED = {'R1-MA-05-042', 'R2-MA-05-053', 'R3-MA-05-010'}  # answered by another model


def rd(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(path, rows, cols=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, cols or list(rows[0]), restval='')
        w.writeheader()
        w.writerows(rows)


with open(sample, encoding='utf-8') as f:
    items = {d['id']: d for d in map(json.loads, f)}
# one table per round: what each judge answered (the judges' short notes stay in the answer files)
with open(os.path.join(jd, 'key_map.jsonl'), encoding='utf-8') as f:
    keys = [json.loads(x) for x in f]
crit = []
for r in (1, 2, 3):
    answers, rows = {}, []
    d = os.path.join(jd, 'verdicts', 'round%d' % r)
    for name in os.listdir(d):
        with open(os.path.join(d, name), encoding='utf-8-sig') as f:
            a = json.load(f)
        answers.update({(a['batch_id'], v['key']): {c: x for c, x in v.items() if c not in ('key', 'note')} for v in a['verdicts']})
    for k in keys:
        if k['round'] == r:
            it, v = items[k['id']], answers.get((k['batch_id'], k['key']))
            rows.append({'batch_id': k['batch_id'], 'key': k['key'], 'id': k['id'], 'group': it['group'], 'kind': it['kind'],
                         'used': 'no: other model' if k['batch_id'] in DROPPED else 'no: no answer' if v is None else 'yes', **(v or {})})
    head = ['batch_id', 'key', 'id', 'group', 'kind', 'used']
    wr(O('verdict_tables', 'round%d.csv' % r), rows, head + sorted({c for x in rows for c in x} - set(head)))
# merged verdicts, one line per item and criterion
rows = []
with open(W('main', 'merged', 'merged.jsonl'), encoding='utf-8') as f:
    for m in map(json.loads, f):
        it = items[m['id']]
        for c, v in m['verdict'].items():
            rows.append({'id': m['id'], 'module': it['module'], 'group': it['group'], 'q': it['q'], 'type': it['type'], 'kind': it['kind'], 'criterion': c,
                         'votes': ' '.join(map(str, m['votes'][c])), 'verdict': 'no result' if v is None else v, 'flag': m['flags'].get(c, '')})
wr(O('merged', 'merged.csv'), rows)
for name, src in (('reliability.csv', ('main', 'merged')), ('problems.csv', ('main', 'merged_protocol'))):
    shutil.copyfile(W(*src, name), O('merged', name))
# result tables: 20 questions, and both groups side by side
for name in ('regular20', 'with_q018'):
    shutil.rmtree(O('results', name), ignore_errors=True)
    shutil.copytree(W('main', name), O('results', name))
p = O('results', 'regular20', 'matrices.csv')
wr(p, [r for r in rd(p) if r['group'] == 'regular'])
for name in os.listdir(O('results', 'with_q018', 'tables')):
    if name.endswith('_regular.tex'):  # the same files are in regular20/
        os.remove(O('results', 'with_q018', 'tables', name))
# every MA-04 figure says that the layout of the texts gave the system's decision away
NOTE = 'unmasked layout, not final'
for folder in ('regular20', 'with_q018'):
    for name in ('precision.csv', 'per_question.csv', 'breakdown.csv', 'contrasts.csv', 'matrices.csv'):
        rows = rd(O('results', folder, name))
        for r in rows:
            r['note'] = NOTE if (r.get('module') or r.get('contrast') or r.get('table')).upper().replace('-', '').startswith('MA04') else ''
        wr(O('results', folder, name), rows)
    p = O('results', folder, 'REPORT.md')
    with open(p, encoding='utf-8') as f:
        text = f.read()
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.replace('## MA-04 병합\n', '## MA-04 병합\n\n**형식을 가리지 않은 심사의 값이며 최종이 아니다.** 두 글의 줄바꿈만으로 시스템의 병합 여부를 가려낼 수 있었다(METHOD.md 5절).\n'))
    for name in os.listdir(O('results', folder, 'tables')):
        if name.startswith('ma04'):
            p = O('results', folder, 'tables', name)
            with open(p, encoding='utf-8') as f:
                text = f.read()
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write('% MA-04: 형식을 가리지 않은 심사의 값. 최종이 아니다\n' + text)
# the same numbers under other choices
runs = [('main', 'main/regular20'), ('two_votes_differ_lower', 'main/regular20_protocol_rule'), ('other_model_included', 'all_answers/regular20')]
runs += [('without_round%d' % r, 'without_round%d/regular20' % r) for r in (1, 2, 3)] + [('round%d_only' % r, 'round%d_only/regular20' % r) for r in (1, 2, 3)]
table = {}
for name, folder in runs:
    got = [((r['module'], r['kind'] + ': ' + r['outcome'], '%'), r['precision_pct'], r['n']) for r in rd(W(folder, 'precision.csv'))]
    got += [((r['contrast'][:5], r['contrast'][6:], 'pp'), r['difference_pp'], '') for r in rd(W(folder, 'contrasts.csv'))]
    got += [(('MA-06', r['measure'], r['unit']), r['value'], r['n']) for r in rd(W(folder, 'ranking_summary.csv'))]
    for k, v, n in got:
        row = table.setdefault(k, {'module': k[0], 'measure': k[1], 'unit': k[2]})
        row[name], row[name + '_n'] = v, n
for r in table.values():
    r['note'] = NOTE if r['module'] == 'MA-04' else ''
wr(O('results', 'sensitivity.csv'), list(table.values()), ['module', 'measure', 'unit'] + [x for n, _ in runs for x in (n, n + '_n')] + ['note'])
print('collected into', os.path.basename(os.path.abspath(out)))
