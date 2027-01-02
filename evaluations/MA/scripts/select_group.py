"""Keep one group of the sample and of reliability.csv, so that analyze.py runs on it alone.
usage: python -I select_group.py <sample.jsonl> <reliability.csv> <group> <out dir>
Writes <out dir>/sample.jsonl and <out dir>/reliability.csv. group: regular (20 questions) or exception (Q-018).
"""
import csv
import json
import os
import sys
sample, rel, group, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
with open(sample, encoding='utf-8') as f, open(os.path.join(out, 'sample.jsonl'), 'w', encoding='utf-8', newline='\n') as g:
    g.writelines(x for x in f if x.strip() and json.loads(x)['group'] == group)
with open(rel, encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))
with open(os.path.join(out, 'reliability.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(r for r in rows if r['group'] == group)
