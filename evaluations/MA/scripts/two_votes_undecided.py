"""Apply the rule for items with two votes: agree -> that label, differ -> undecided (no result).
merge_verdicts.py takes the lower value there (PROTOCOL.md section 4). This changes only those cells and recounts items_without_result.
usage: python -I two_votes_undecided.py <sample.jsonl> <merged dir> <out dir>
"""
import csv
import json
import os
import sys
sample, src, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
with open(sample, encoding='utf-8') as f:
    items = {d['id']: d for d in map(json.loads, f)}
rows, empty, changed = [], {}, {}
with open(os.path.join(src, 'merged.jsonl'), encoding='utf-8') as f:
    for r in map(json.loads, f):
        it = items[r['id']]
        for c in r['verdict']:
            k = (it['module'], it['group'], it['type'], c)
            if r['flags'].get(c) == 'two votes differ: lower':
                r['verdict'][c], r['flags'][c] = None, 'two votes differ: undecided'
                changed[k] = changed.get(k, 0) + 1
            empty[k] = empty.get(k, 0) + (r['verdict'][c] is None)
        rows.append(r)
with open(os.path.join(out, 'merged.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
with open(os.path.join(src, 'reliability.csv'), encoding='utf-8-sig', newline='') as f:
    rel = list(csv.DictReader(f))
for r in rel:
    k = (r['module'], r['group'], r['type'], r['criterion'])
    r['two_votes_differ'] = changed.get(k, 0)
    r['items_without_result'] = empty[k]
with open(os.path.join(out, 'reliability.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, list(rel[0]))
    w.writeheader()
    w.writerows(rel)
print('undecided cells', sum(changed.values()), changed)
