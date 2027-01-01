"""Can the system's merge decision be read from the layout of the MA-04 batches alone? Reads the real batch files.
usage: python -I check_format_leak.py <judging dir> <sample.jsonl>
Rule: a line break inside the first 650 characters of text b (end mark of the batch removed) = not merged. key_map is used only to score.
"""
import collections
import json
import os
import re
import sys
jd, sample = sys.argv[1:3]
items = {d['id']: d for d in map(json.loads, open(sample, encoding='utf-8'))}
keys = {(k['batch_id'], k['key']): k['id'] for k in map(json.loads, open(os.path.join(jd, 'key_map.jsonl'), encoding='utf-8'))}
res = collections.Counter()
for (bid, key), id_ in keys.items():
    if '-MA-04' in bid:
        res[(items[id_]['group'], 'shown')] += 1
for bid in sorted({b for b, _ in keys if '-MA-04' in b}):
    text = open(os.path.join(jd, 'batches', 'round' + bid[1], bid + '.md'), encoding='utf-8').read()
    for block in re.split(r'(?m)^### ', text.split('\n# 항목\n', 1)[1])[1:]:
        key, rest = block.split('\n', 1)
        b = re.split(r'(?m)^- b: ', rest, maxsplit=1)[1]
        b = re.sub(r'\s*# 묶음 끝.*', '', b, flags=re.S).strip()
        it = items[keys[(bid, key)]]
        said_merged = '\n' not in b[:650]
        res[(it['group'], 'right')] += said_merged == (it['kind'] in ('other_version', 'also_covers'))
for g in ('regular', 'exception'):
    print(g, 'decision read from layout: %d of %d presentations' % (res[(g, 'right')], res[(g, 'shown')]))
