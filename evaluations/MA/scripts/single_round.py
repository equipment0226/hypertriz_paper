"""Take the votes of one round alone as the result, to see how much the rounds differ. No majority.
usage: python -I single_round.py <judging dir> <verdicts dir> <round> <out merged.jsonl>
"""
import json
import os
import sys
jd, vd, rnd, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
os.makedirs(os.path.dirname(out), exist_ok=True)
ans = {}
d = os.path.join(vd, 'round%d' % rnd)
for name in os.listdir(d):
    with open(os.path.join(d, name), encoding='utf-8-sig') as f:
        a = json.load(f)
    for v in a['verdicts']:
        ans[(a['batch_id'], v['key'])] = {c: x for c, x in v.items() if c not in ('key', 'note')}
with open(os.path.join(jd, 'key_map.jsonl'), encoding='utf-8') as f, open(out, 'w', encoding='utf-8', newline='\n') as g:
    for k in map(json.loads, f):
        if k['round'] == rnd:
            g.write(json.dumps({'id': k['id'], 'verdict': ans.get((k['batch_id'], k['key']), {})}) + '\n')
