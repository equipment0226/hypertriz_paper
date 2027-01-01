"""Items that the 21 stored runs do not contain (resource catalogue, scope definitions and citations, local problem and IFR texts),
taken from run folders in the format of evaluations/runs/<question>_A/ (orders.csv + answers/).
usage: python -I extract_stage_records.py <contexts.json> <out jsonl> <run folder> [<run folder> ...]
Only folders whose name ends in _A or _A_r2 are accepted (both structures switched on).
"""
import csv
import json
import os
import re
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

ctx = json.load(open(sys.argv[1], encoding='utf-8'))
out, folders = sys.argv[2], sys.argv[3:]
items = []
norm = lambda s: re.sub(r'\s+', '', s or '')


def add(type_, kind, q, run, name, payload, meta, na=(), settled=None):
    it = {'id': '%s|%s|%s' % (type_, run, name), 'module': C.TYPES[type_][0], 'type': type_, 'kind': kind, 'q': q, 'payload': payload, 'meta': {**meta, 'run': run}}
    if na:
        it['not_applicable'] = list(na)
    if settled:  # wrong by the records alone; no judge is asked
        it['settled'] = settled
    items.append(it)


for folder in folders:
    run = os.path.basename(os.path.normpath(folder))
    m = re.fullmatch(r'(Q-\d{3})_A(_r\d)?', run)
    if not m or m.group(1) not in ctx:
        raise SystemExit('not a condition-A run of a known question: ' + run)
    q = m.group(1)
    pre, ana, skipped, unclear = [], [], 0, 0
    with open(os.path.join(folder, 'orders.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r['outcome'].startswith('accepted') or r['stage'] not in ('자원과 범위 분석', '문제 확장 분석'):
                continue
            path = os.path.join(folder, 'answers', r['order_id'] + '.json')
            d = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
            if 'resource_catalog' in d:
                pre.append((r['order_id'].split('~')[0], d))
            elif 'local_problems' in d:
                ana.append(d)
            else:
                skipped += 1
    scopes = []  # (problem, set, scope) is the key; the same IFR text may stand in several scopes
    for pid, d in sorted(pre, key=lambda x: x[0]):
        cat = {x.get('resource_id'): x for x in d['resource_catalog']}
        base = next((s for s in d['problem_sets'] if s.get('is_original')), d['problem_sets'][0])
        name = lambda x: x.get('name', '') + (' (조건: %s)' % x['condition'] if x.get('condition') else '')

        def chain(x):
            res, seen = [], set()
            while x and x.get('parent_id') in cat and x['parent_id'] not in seen:
                seen.add(x['parent_id'])
                x = cat[x['parent_id']]
                res.insert(0, name(x))
            return res
        for rid, x in cat.items():
            up = chain(x)
            root = not x.get('parent_id') and str(x.get('depth')) in ('0', 'None')
            lost = not root and x.get('parent_id') not in cat  # below the root, and its parent is not named or does not exist
            add('resource', 'depth_%s' % x.get('depth'), q, run, '%s/%s' % (pid, rid),
                {'system': base['target'], 'problem': base['key_problem'], 'resource': name(x), 'resource_type': x.get('resource_type', ''), 'parents_from_top': up},
                {'depth': x.get('depth'), 'basis': x.get('basis')}, ('parent_ok',) if root else (), {'parent_ok': 0} if lost else None)
        for si, st in enumerate(d['problem_sets'], 1):
            for ci, sc in enumerate(st['scopes'], 1):
                key = '%s/%d.%d' % (pid, si, ci)
                add('scope_record', 'scope_record', q, run, key,
                    {'problem': base['key_problem'], 'target': st['target'], 'scope': sc['scope_definition'], 'zone': sc.get('operative_zone', '')},
                    {'level': sc['scope_level'], 'original_target': bool(st.get('is_original'))})
                scopes.append((key, norm(sc.get('ifr')), norm(sc.get('key_problem')), sc))
                for rid in dict.fromkeys(sc.get('resource_ids', [])):
                    if rid not in cat:
                        add('scope_link', 'scope_link', q, run, '%s>%s' % (key, rid), {'target': st['target'], 'scope': sc['scope_definition'], 'resource': '(목록에 없는 자원)'},
                            {'depth': None, 'level': sc['scope_level']}, settled={'belongs': 0})
                    else:
                        add('scope_link', 'scope_link', q, run, '%s>%s' % (key, rid),
                            {'target': st['target'], 'scope': sc['scope_definition'], 'zone': sc.get('operative_zone', ''), 'resource': name(cat[rid]), 'parents_from_top': chain(cat[rid])},
                            {'depth': cat[rid].get('depth'), 'level': sc['scope_level']})
    for d in ana:
        orig = next((p for p in d['local_problems'] if p.get('is_original_ifr')), None)
        same = [s for s in scopes if orig and s[1] == norm(orig.get('ifr'))]
        if len(same) > 1:
            same = [s for s in same if s[2] == norm(orig.get('key_problem'))]
        sc = same[0][3] if len(same) == 1 else None  # still several: say so, do not take the last one
        unclear += len(same) > 1
        if not orig:
            skipped += 1
            continue
        rel = {m['mapping_id']: m.get('relation', '') for m in d.get('resource_mappings', [])}
        for i, p in enumerate(d['local_problems']):
            own = p is orig
            payload = {'scope': sc['scope_definition'] if sc else '(범위 이름을 찾지 못함)', 'local_problem': p.get('key_problem', ''), 'ifr': p.get('ifr', ''),
                       'resource_relations': [rel[m] for m in p.get('mapping_ids', []) if m in rel]}
            if not own:
                payload['original_pair'] = {'problem': orig['key_problem'], 'ifr': orig['ifr']}
            add('local_record', 'original' if own else 'additional', q, run, '%s/%d' % (d['scope_id'], i), payload,
                {'level': sc['scope_level'] if sc else None, 'scope_key': same[0][0] if sc else None, 'local_id': p.get('local_problem_id')}, ('not_paraphrase',) if own else ())
    print(run, 'analysis answers', len(pre), 'expansion answers', len(ana), 'skipped', skipped, 'scope not decided', unclear)
if len({i['id'] for i in items}) != len(items):
    raise SystemExit('duplicate ids')
C.write_jsonl(out, items)
kinds = {}
for i in items:
    kinds[(i['type'], i['kind'])] = kinds.get((i['type'], i['kind']), 0) + 1
print(kinds)
