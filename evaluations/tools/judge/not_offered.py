"""Post-hoc sensitivity: the useful principles of every run without the solutions the server does not offer.

usage: python -I not_offered.py <joined folder> <out folder> [--offered <folder of regenerated lists>]

<joined folder> is the output of join_parts.py (manifest.json and analysis/principles.csv).
The offered flag of a solution is read from <extracted>/<run id>/solutions.jsonl.offered.csv, which
extract_solutions.py writes; for runs extracted before that list existed, --offered names a folder
that holds <run id>/solutions.jsonl.offered.csv made again with the present tools.
A principle counts for a run when at least one useful solution of that run in it is offered.
The grouping and the verdicts are the ones of the main analysis; nothing is judged again.
Writes not_offered_runs.csv, not_offered_contrasts.csv and not_offered.md.
"""
import argparse
import csv
import io
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge_lib import read_json  # noqa
import stats  # noqa

CONTRASTS = [
    ('A-B', {'A': 1, 'B': -1}),
    ('C-D', {'C': 1, 'D': -1}),
    ('A-C', {'A': 1, 'C': -1}),
    ('B-D', {'B': 1, 'D': -1}),
    ('(A-B)-(C-D)', {'A': 1, 'B': -1, 'C': -1, 'D': 1}),
    ('((A+B)-(C+D))/2', {'A': .5, 'B': .5, 'C': -.5, 'D': -.5}),
    ('((A+C)-(B+D))/2', {'A': .5, 'C': .5, 'B': -.5, 'D': -.5}),
    ('A-A_r2', {'A': 1, 'A_r2': -1}),
    ('A-BASE', {'A': 1, 'BASE': -1}),
]


def rows(path):
    with io.open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('joined')
    ap.add_argument('out')
    ap.add_argument('--offered')
    a = ap.parse_args()
    man = read_json(os.path.join(a.joined, 'manifest.json'))
    prin = rows(os.path.join(a.joined, 'analysis', 'principles.csv'))
    planned = [r for r in rows(os.path.join(a.joined, 'analysis', 'runs.csv')) if r['set'] == 'as planned']
    os.makedirs(a.out, exist_ok=True)
    run_rows, counts = [], {}
    for q in sorted(man['questions']):
        e = man['questions'][q]
        work = os.path.normpath(os.path.join(a.joined, e['work']))
        part = os.path.dirname(os.path.dirname(os.path.dirname(work)))
        keys = {r['key']: (r['run'], r['solution_id']) for r in rows(os.path.join(work, 'private', 'key_map.csv'))}
        ids = {r['run']: r['run_id'] for r in planned if r['question'] == q}
        offered = {}
        for label, rid in ids.items():
            if rid == 'single call':
                continue  # the single call has no server list
            path = os.path.join(part, 'extracted', rid, 'solutions.jsonl.offered.csv')
            if not os.path.exists(path) and a.offered:
                path = os.path.join(a.offered, rid, 'solutions.jsonl.offered.csv')
            if not os.path.exists(path):
                sys.exit('%s %s: no list of offered solutions (%s)' % (q, label, rid))
            for r in rows(path):
                offered[(label, r['solution_id'])] = r['offered'] == '1'
        for label in ids:
            mine = [k for k, (run, sid) in keys.items() if run == label]
            out_of = [k for k in mine if offered.get(keys[k], True) is False]
            plan = kept = useful_out = 0
            for p in (p for p in prin if p['question'] == q):
                ks = [k for k in p['keys'].split() if k in keys and keys[k][0] == label]
                if ks:
                    plan += 1
                    kept += any(k not in out_of for k in ks)
                    useful_out += sum(k in out_of for k in ks)
            counts[(q, label)] = (plan, kept)
            run_rows.append({'question': q, 'run': label, 'run_id': ids[label], 'solutions': len(mine),
                             'not_offered': len(out_of), 'useful_not_offered': useful_out, 'useful_principles': plan,
                             'useful_principles_offered_only': kept})
    con_rows = []
    for name, w in CONTRASTS:
        for way, at in (('as planned', 0), ('offered only', 1)):
            d = []
            for q in sorted(man['questions']):
                if all((q, r) in counts for r in w):
                    d.append(sum(w[r] * counts[(q, r)][at] for r in w))
            lo, hi = stats.bootstrap(d) if len(d) >= 3 else (None, None)
            con_rows.append({'contrast': name, 'set': way, 'n': len(d), 'mean': '%.2f' % stats.mean(d) if d else '',
                             'up': sum(x > 0 for x in d), 'same': sum(x == 0 for x in d), 'down': sum(x < 0 for x in d),
                             'low95': '' if lo is None else '%.2f' % lo, 'high95': '' if hi is None else '%.2f' % hi,
                             'sign_flip_p': '' if not d else '%.4f' % stats.sign_flip(d),
                             'differences': ' '.join('%g' % x for x in d)})
    for name, data in (('not_offered_runs.csv', run_rows), ('not_offered_contrasts.csv', con_rows)):
        with io.open(os.path.join(a.out, name), 'w', encoding='utf-8-sig', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(data[0]))
            wr.writeheader()
            wr.writerows(data)
    touched = [r for r in run_rows if r['not_offered']]
    lines = ['# 서버가 내놓지 않는 해법을 뺀 민감도 분석 (사후)', '',
             '심사 계획서에 없던 분석이다. 판정과 원리 묶기는 본 분석의 것을 그대로 쓰고, 서버가 사용자에게 내놓지 않는 해법만 빼고 실행별 유용 원리 수를 다시 센다.', '',
             '실행 %d건, 해법 %d건 가운데 내놓지 않는 해법 %d건(그중 유용 판정 %d건), 해당 실행 %d건.' % (
                 len(run_rows), sum(r['solutions'] for r in run_rows), sum(r['not_offered'] for r in run_rows),
                 sum(r['useful_not_offered'] for r in run_rows), len(touched)), '',
             '| 문항 | 실행 | 해법 | 내놓지 않는 해법 | 그중 유용 | 유용 원리 | 내놓는 해법만의 유용 원리 |', '| --- | --- | --- | --- | --- | --- | --- |']
    lines += ['| %(question)s | %(run)s | %(solutions)s | %(not_offered)s | %(useful_not_offered)s | %(useful_principles)s | %(useful_principles_offered_only)s |' % r for r in touched]
    lines += ['', '| 대비 | 집계 | n(문항) | 평균 | 증가 | 같음 | 감소 | 95% 하한 | 95% 상한 | 순열 p | 문항별 차이 |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    lines += ['| %(contrast)s | %(set)s | %(n)s | %(mean)s | %(up)s | %(same)s | %(down)s | %(low95)s | %(high95)s | %(sign_flip_p)s | %(differences)s |' % r for r in con_rows]
    lines += ['', '순열 p는 차이의 부호를 바꾸는 모든 경우를 센 양측 값이고, 구간은 문항을 다시 뽑은 백분위수 95% 구간이다(n이 3보다 작으면 내지 않음).', '']
    with io.open(os.path.join(a.out, 'not_offered.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('runs %d, solutions %d, not offered %d (useful %d), runs touched %d' % (
        len(run_rows), sum(r['solutions'] for r in run_rows), sum(r['not_offered'] for r in run_rows),
        sum(r['useful_not_offered'] for r in run_rows), len(touched)))


if __name__ == '__main__':
    main()
