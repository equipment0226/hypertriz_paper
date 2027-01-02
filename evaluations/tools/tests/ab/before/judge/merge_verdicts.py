"""Combine the three judging rounds of one question and join them with the source map.

usage: python -I merge_verdicts.py <manifest.json> <question> <work dir> [--group-rounds 3] [--accept-missing]

Reads <work dir>/verdicts/<batch id>.json (the judge's reply, as it came) and, if a batch was
asked again, <batch id>.retry1.json. The first valid verdict of a key counts.
Writes <work dir>/tables/: verdicts.csv, per_run.csv, missing.csv, and the input for the
grouping judge in <work dir>/group/<group id>.md. Exit code 2 while verdicts are missing, unless
--accept-missing says that they were asked for twice and will not come.

useful: most rounds found G = 1, C = 1 and M = 2 together. useful_by_criterion: the majority of
each criterion taken alone. The second set holds the first, so the grouping judge gets the second
and both can be counted from one grouping.
"""
import argparse
import hashlib
import os
import random
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa
from check_verdicts import ALLOWED, parse_reply



def majority(values):
    """Mode; two readable rounds that differ give the lower value; three different values of M
    give the middle one; fewer than two readable rounds give None (unresolved)."""
    v = [x for x in values if x is not None]
    if len(v) < 2:
        return None
    top, n = collections.Counter(v).most_common(1)[0]
    if n > len(v) / 2:
        return top
    return sorted(v)[(len(v) - 1) // 2]


def load_batch(folder, batch, problems):
    got = {}
    names = [batch['batch'] + x for x in ('.json', '.retry1.json')]
    for name in names:
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig') as f:
            d = parse_reply(f.read())
        if d is None or not isinstance(d.get('verdicts'), list):
            problems.append({'batch': batch['batch'], 'file': name, 'key': '', 'problem': 'reply not readable as JSON'})
            continue
        if d.get('batch') != batch['batch']:
            problems.append({'batch': batch['batch'], 'file': name, 'key': '', 'problem': 'batch id in the reply differs'})
        here = collections.Counter(v.get('key') for v in d['verdicts'] if isinstance(v, dict))
        for v in d['verdicts']:
            k = v.get('key') if isinstance(v, dict) else None
            bad = None
            if k not in batch['keys']:
                bad = 'key not in this batch'
            elif here[k] > 1:
                bad = 'key judged twice in one reply'
            elif any(type(v.get(c)) is not int or v[c] not in ok for c, ok in ALLOWED.items()):
                bad = 'value missing or outside the scale'
            if bad:
                problems.append({'batch': batch['batch'], 'file': name, 'key': k, 'problem': bad})
            elif k not in got:
                got[k] = v
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('manifest')
    ap.add_argument('question')
    ap.add_argument('work')
    ap.add_argument('--group-rounds', type=int, default=3)
    ap.add_argument('--accept-missing', action='store_true')
    ap.add_argument('--prompts')
    a = ap.parse_args()
    priv, tables = os.path.join(a.work, 'private'), os.path.join(a.work, 'tables')
    plan = read_json(os.path.join(priv, 'batches.json'))
    keys = read_csv(os.path.join(priv, 'key_map.csv'))
    shown = read_json(os.path.join(priv, 'shown.json'))
    base = os.path.dirname(os.path.abspath(a.manifest))
    records = {}
    for label, path in read_json(a.manifest)['questions'][a.question]['solutions'].items():
        for r in read_jsonl(os.path.join(base, path)):
            records[(label, r['solution_id'])] = r
            for n, v in enumerate(r.get('versions') or [], 1):
                records[(label, '%s-C%d' % (r['solution_id'], n))] = {**r, 'origin': v['origin'],
                                                                      'origin_ideation': v['origin_ideation'], 'rows': [{'row': x} for x in v['rows']], 'raw_idea_count': len(v['refs'])}
    problems, rounds, places = [], collections.defaultdict(dict), {}
    for b in plan['batches']:
        with open(os.path.join(a.work, 'judge', b['batch'] + '.md'), 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != b['sha256']:
                problems.append({'batch': b['batch'], 'file': b['batch'] + '.md', 'key': '', 'problem': 'batch file changed after it was written'})
        got = load_batch(os.path.join(a.work, 'verdicts'), b, problems)
        for i, k in enumerate(b['keys']):
            places[(k, b['round'])] = (b['batch'], i + 1, len(b['keys']))
            if k in got:
                rounds[k][b['round']] = got[k]
    nr = plan['rounds']
    rows, missing = [], []
    for m in keys:
        k, src = m['key'], records[(m['run'], m['solution_id'])]
        row = {'question': a.question, 'key': k, 'run': m['run'], 'solution_id': m['solution_id'],
               'origin': src.get('origin', ''), 'origin_ideation': src.get('origin_ideation', ''),
               'rows': ' '.join(x['row'] for x in src.get('rows') or []), 'raw_idea_count': src.get('raw_idea_count', ''),
               'selected_for_research': {True: 1, False: 0}.get(src.get('selected_for_research'), ''),
               'chars_shown': m['chars_shown'], 'cut': m['cut'], 'leak_words': m['leak_words']}
        ys = []
        for r in range(1, nr + 1):
            v = rounds[k].get(r)
            bid, pos, size = places[(k, r)]
            row['pos_r%d' % r], row['size_r%d' % r] = pos, size
            for c in ALLOWED:
                row['%s_r%d' % (c, r)] = v[c] if v else ''
            ys.append(int(v['G'] == 1 and v['C'] == 1 and v['M'] == 2) if v else None)
            row['useful_r%d' % r] = ys[-1] if v else ''
            if not v:
                missing.append({'round': r, 'batch': bid, 'key': k})
        for c in ALLOWED:
            vals = [rounds[k][r][c] if r in rounds[k] else None for r in range(1, nr + 1)]
            mj = majority(vals)
            row[c] = '' if mj is None else mj
            row['agree_' + c] = '' if None in vals else int(len(set(vals)) == 1)
        row['rounds_read'] = len(rounds[k])
        row['unresolved'] = int(len(rounds[k]) < 2)
        y = majority(ys)
        row['useful'] = 0 if y is None else y
        row['useful_by_criterion'] = int(row['G'] == 1 and row['C'] == 1 and row['M'] == 2)
        assert row['useful'] <= row['useful_by_criterion']
        row['agree_useful'] = '' if None in ys else int(len(set(ys)) == 1)
        rows.append(row)
    write_csv(os.path.join(tables, 'verdicts.csv'), rows)
    write_csv(os.path.join(tables, 'missing.csv'), missing, ['round', 'batch', 'key'])
    write_csv(os.path.join(tables, 'reply_problems.csv'), problems, ['batch', 'file', 'key', 'problem'])
    per = []
    for run in RUN_ORDER:
        x = [r for r in rows if r['run'] == run]
        if x:
            per.append({'question': a.question, 'run': run, 'solutions': len(x), 'G1': sum(r['G'] == 1 for r in x),
                        'C1': sum(r['C'] == 1 for r in x), 'M0': sum(r['M'] == 0 for r in x), 'M1': sum(r['M'] == 1 for r in x),
                        'M2': sum(r['M'] == 2 for r in x), 'useful_solutions': sum(r['useful'] for r in x),
                        'useful_by_criterion': sum(r['useful_by_criterion'] for r in x), 'unresolved': sum(r['unresolved'] for r in x),
                        'all_rounds_agree_on_useful': sum(r['agree_useful'] == 1 for r in x)})
    write_csv(os.path.join(tables, 'per_run.csv'), per)

    done = not missing or a.accept_missing
    useful = sorted(r['key'] for r in rows if r['useful_by_criterion'])
    prompt = prompt_text('GROUP_PROMPT.md', a.prompts)
    gdir = os.path.join(a.work, 'group')
    os.makedirs(gdir, exist_ok=True)
    for f in os.listdir(gdir):
        if re.match(r'P[0-9a-f]{8}\.md$', f):
            os.remove(os.path.join(gdir, f))
    groups = []
    if done and useful:
        for r in range(1, a.group_rounds + 1):
            seed = '%d|%s|group%d' % (plan['seed'], a.question, r)
            order = list(useful)
            random.Random(seed).shuffle(order)
            gid = 'P' + hashlib.sha256((seed + '|' + ','.join(useful)).encode()).hexdigest()[:8]
            text = prompt + '\n---\n\n# 원리 묶기 자료\n\n묶음 번호: %s\n\n## 문제\n\n%s\n\n## 해법 %d개\n' % (gid, plan['question_text'], len(order))
            for k in order:
                s = shown[k]
                text += '\n### %s\n\n- 이름: %s\n- 작동 원리: %s\n- 구현: %s\n' % (k, s['name'], s['mechanism'], s['implementation'])
            write_text(os.path.join(gdir, gid + '.md'), text)
            groups.append({'batch': gid, 'round': r, 'seed': seed, 'keys': order, 'sha256': hashlib.sha256(text.encode()).hexdigest()})
    write_json(os.path.join(priv, 'group_batches.json'), {'question': a.question, 'final': done, 'missing_accepted': len(missing) if done else 0, 'useful': useful,
                                                            'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(), 'batches': groups})
    print('%s: %d solutions, %d useful, %d verdicts missing, %d reply problems, %d grouping files' % (
        a.question, len(rows), sum(r['useful'] for r in rows), len(missing), len(problems), len(groups)))
    if not done:
        print('ask again for: ' + ', '.join(sorted({m['batch'] for m in missing})))
        sys.exit(2)


if __name__ == '__main__':
    main()
