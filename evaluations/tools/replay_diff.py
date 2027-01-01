"""Where do submitted replay answers differ from the replay list? Prints path and a short window, no full answers."""
import json, sys, os, csv
sys.stdout.reconfigure(encoding='utf-8')
d, rp = sys.argv[1], sys.argv[2]
rep = json.load(open(rp, encoding='utf-8'))
comp = json.load(open(os.path.join(d, 'compliance.json'), encoding='utf-8'))['replay']
def diff(a, b, path=''):
    out = []
    if type(a) != type(b): out.append((path, 'type', type(a).__name__, type(b).__name__))
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append((path + '/' + k, 'only submitted', '', json.dumps(b[k], ensure_ascii=False)[:70]))
            elif k not in b: out.append((path + '/' + k, 'only in list', json.dumps(a[k], ensure_ascii=False)[:70], ''))
            else: out += diff(a[k], b[k], path + '/' + k)
    elif isinstance(a, list):
        if len(a) != len(b): out.append((path, 'list length', len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)): out += diff(x, y, path + '[%d]' % i)
    elif a != b:
        sa, sb = str(a), str(b)
        i = next((k for k in range(min(len(sa), len(sb))) if sa[k] != sb[k]), min(len(sa), len(sb)))
        out.append((path, 'value', sa[max(0, i-18):i+34], sb[max(0, i-18):i+34]))
    return out
ents = {(e['stage'], e['label']): e for e in rep['entries']}
for e in comp['entries']:
    if e['identical']: continue
    src = ents[(e['stage'], e['label'])]['answer']
    if isinstance(src, str): src = json.loads(src)
    for oid in e['order_ids']:
        p = os.path.join(d, 'answers', oid + '.json')
        sub = json.load(open(p, encoding='utf-8'))
        dd = diff(src, sub)
        print(e['label'], oid, 'chars', len(json.dumps(src, ensure_ascii=False)), 'differences', len(dd))
        for x in dd[:6]: print('   ', x)
rows = list(csv.DictReader(open(os.path.join(d, 'answers_history.csv'), encoding='utf-8-sig')))
print('history rows', len(rows), 'accepted', sum(r['outcome'] == 'accepted' for r in rows), '| helpers', sorted({r['helper'] for r in rows}), '| stages', sorted({r['stage'] for r in rows}))
