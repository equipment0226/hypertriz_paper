"""Majority of three rounds, agreement per item, Fleiss' kappa.
usage: python -I merge_verdicts.py <batches out dir> <verdicts dir> <sample.jsonl> <out dir>
Reads <verdicts>/round<N>/<batch id>.json: the file a judge wrote. Writes merged.jsonl, reliability.csv, problems.csv.
Rules: text around the JSON object is ignored; an unknown key, a repeated key or a value outside the scale is a missing vote.
Three votes: the majority; on a three-level scale with three different values the middle one; on names with three different values no result.
Two votes that differ: the lower value, flagged (names: no result). Fewer than two votes: no result.
"""
import collections
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

bdir, vdir, sample_path, out = sys.argv[1:5]
items = {x['id']: x for x in C.read_jsonl(sample_path)}
keys = collections.defaultdict(dict)
for k in C.read_jsonl(os.path.join(bdir, 'key_map.jsonl')):
    keys[k['batch_id']][k['key']] = k
votes = collections.defaultdict(dict)   # (item, criterion) -> {round: value}
problems = []


def read_answer(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    dec = json.JSONDecoder()
    at = text.find('{')
    while at >= 0:
        try:
            obj, _ = dec.raw_decode(text[at:])
            if isinstance(obj, dict) and isinstance(obj.get('verdicts'), list):
                return obj
        except ValueError:
            pass
        at = text.find('{', at + 1)
    return None


def valid(value, scale):
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, str) and value.strip() in map(str, scale):
        return next(s for s in scale if str(s) == value.strip())
    return value if not isinstance(value, float) and value in scale else None


for bid, known in sorted(keys.items()):
    path = os.path.join(vdir, 'round' + bid[1], bid + '.json')
    if not os.path.exists(path):
        problems.append({'batch_id': bid, 'key': '', 'criterion': '', 'problem': 'no answer file'})
        continue
    ans = read_answer(path)
    if ans is None or ans.get('batch_id') not in (None, bid):
        problems.append({'batch_id': bid, 'key': '', 'criterion': '', 'problem': 'unreadable' if ans is None else 'answer of another batch'})
        continue
    got = collections.defaultdict(list)
    for v in ans['verdicts']:
        if isinstance(v, dict):
            got[v.get('key')].append(v)
    for key in got:
        if key not in known:
            problems.append({'batch_id': bid, 'key': str(key), 'criterion': '', 'problem': 'unknown key'})
    for key, k in known.items():
        vs = got.get(key, [])
        if len(vs) != 1:
            problems.append({'batch_id': bid, 'key': key, 'criterion': '', 'problem': 'missing item' if not vs else 'repeated key'})
            continue
        for c, scale in C.criteria_of(items[k['id']]).items():
            x = valid(vs[0].get(c), scale)
            if x is None:
                problems.append({'batch_id': bid, 'key': key, 'criterion': c, 'problem': 'missing or invalid value'})
            else:
                votes[(k['id'], c)][k['round']] = x

merged, rel = [], collections.defaultdict(list)
for id_, it in items.items():
    row = {'id': id_, 'verdict': {}, 'votes': {}, 'agreement': {}, 'flags': {}}
    for c, scale in C.criteria_of(it).items():
        vs = [v for _, v in sorted(votes.get((id_, c), {}).items())]
        row['votes'][c] = vs
        rel[(it['module'], it['group'], it['type'], c)].append(vs)
        top = collections.Counter(vs).most_common(1)[0] if vs else (None, 0)
        value, flag = (top[0], None) if top[1] >= 2 else (None, 'too few votes')
        if len(vs) >= 2 and top[1] == 1:
            if isinstance(scale[0], str):
                flag = 'no majority'
            else:
                value, flag = sorted(vs)[(len(vs) - 1) // 2], 'three values: middle' if len(vs) == 3 else 'two votes differ: lower'
        row['verdict'][c] = value
        row['agreement'][c] = round(top[1] / len(vs), 3) if vs else None
        if flag:
            row['flags'][c] = flag
    merged.append(row)
C.write_jsonl(os.path.join(out, 'merged.jsonl'), merged)
table = []
for (mod, group, type_, c), rows in sorted(rel.items()):
    full = [r for r in rows if len(r) == C.ROUNDS]
    kappa, po = C.fleiss(full)
    table.append({'module': mod, 'group': group, 'type': type_, 'criterion': c, 'items': len(rows), 'items_with_3_votes': len(full),
                  'unanimous_share': round(sum(len(set(r)) == 1 for r in full) / len(full), 4) if full else '',
                  'pairwise_agreement': '' if po is None else round(po, 4), 'fleiss_kappa': 'undefined (one value only)' if kappa is None and full else '' if kappa is None else round(kappa, 4),
                  'low_agreement': 'yes' if kappa is not None and kappa < C.KAPPA_FLOOR else '',
                  'items_without_result': sum(r['verdict'].get(c, 0) is None for r in merged if (items[r['id']]['group'], items[r['id']]['type']) == (group, type_))})
C.write_csv(os.path.join(out, 'reliability.csv'), table)
C.write_csv(os.path.join(out, 'problems.csv'), problems, ['batch_id', 'key', 'criterion', 'problem'])
print('items', len(merged), 'read problems', len(problems), dict(collections.Counter(p['problem'] for p in problems)))
