"""Put the output of run_ma04b.sh into the layout of evaluations/MA/ma04b (verdict_tables/, merged/, results/).
usage: python -I collect_ma04b.py <folder with key_map.jsonl and verdicts/> <masked sample.jsonl> <work dir> <out dir>
"""
import csv
import json
import os
import shutil
import sys
jd, sample, work, out = sys.argv[1:5]
W = lambda *p: os.path.join(work, *p)
O = lambda *p: os.path.join(out, *p)


def rd(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


items = {d['id']: d for d in map(json.loads, open(sample, encoding='utf-8'))}
keys = [json.loads(x) for x in open(os.path.join(jd, 'key_map.jsonl'), encoding='utf-8')]
for r in (1, 2, 3):
    d, ans = os.path.join(jd, 'verdicts', 'round%d' % r), {}
    for name in os.listdir(d):
        a = json.load(open(os.path.join(d, name), encoding='utf-8-sig'))
        ans.update({(a['batch_id'], v['key']): v['same'] for v in a['verdicts']})
    wr(O('verdict_tables', 'round%d.csv' % r), [{'batch_id': k['batch_id'], 'key': k['key'], 'id': k['id'], 'kind': items[k['id']]['kind'], 'same': ans[k['batch_id'], k['key']]}
                                                for k in keys if k['round'] == r])
wr(O('merged', 'merged.csv'), [{'id': m['id'], 'q': items[m['id']]['q'], 'kind': items[m['id']]['kind'], 'votes': ' '.join(map(str, m['votes']['same'])), 'verdict': m['verdict']['same'], 'flag': m['flags'].get('same', '')}
                               for m in map(json.loads, open(W('main', 'merged', 'merged.jsonl'), encoding='utf-8'))])
shutil.copyfile(W('main', 'merged', 'reliability.csv'), O('merged', 'reliability.csv'))
for name in ('precision.csv', 'per_question.csv', 'breakdown.csv', 'contrasts.csv', 'matrices.csv'):
    rows = [r for r in rd(W('main', 'results', name)) if r.get('group', 'regular') == 'regular']
    for r in rows:  # the analysis names both judgings MA-04 in two tables
        for c in ('contrast', 'table', 'caption'):
            if c in r:
                r[c] = r[c].replace('MA-04 ', 'MA-04b ').replace('ma04_', 'ma04b_')
    wr(O('results', name), rows)
for name in sorted(os.listdir(W('main', 'results', 'tables'))):
    if name.endswith('_regular.tex'):
        text = open(W('main', 'results', 'tables', name), encoding='utf-8').read()
        os.makedirs(O('results', 'tables'), exist_ok=True)
        with open(O('results', 'tables', name.replace('ma04_', 'ma04b_')), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
table = {}
runs = [('main', 'main')] + [(n % r, n % r) for n in ('round%d_only', 'without_round%d') for r in (1, 2, 3)]
for name, folder in runs:
    for r in rd(W(folder, 'results', 'precision.csv')):
        row = table.setdefault((r['kind'], r['outcome']), {'kind': r['kind'], 'outcome': r['outcome']})
        row[name], row[name + '_n'] = r['precision_pct'], r['n']
wr(O('results', 'sensitivity.csv'), list(table.values()))
print('collected into', os.path.basename(os.path.abspath(out)))
