"""MA-04b: the MA-04 pairs of the 20 regular questions again, with the system's decision no longer readable from the layout.
usage: python -I mask_pairs.py <sample.jsonl of MA> <out dir>      then: make_batches.py <out dir>/sample.jsonl <contexts.json> <out dir>/judging
In MA-04 text b of a merged pair was one block (name and condition, or name and summary) and text b of a separate pair was title, line break, mechanism.
Only the name is there for every solution, so both sides show the name alone, on one line, treated in one way:
  title line of a solution | part before ' - ' (em dash) of an "other version" | part before ': ' of an "also covers" entry, or its text when it has no name;
  brackets and what stands in them removed (most names of merged entries carry examples in brackets), a trailing ellipsis removed, at most 50 characters cut at a space, no mark at the cut.
Which solution is a and which is b is drawn by seed. meta.whole_names marks the pairs where both names are shown whole and have 30 characters or more; analyze.py gives them as a separate line.
Writes sample.jsonl (new ids, so new keys) and mask_report.csv (lengths and cuts by kind).
"""
import collections
import os
import re
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

LIMIT = 50


def name_of(text, kind, side):
    if side == 'a' or kind in ('nearest_neighbour', 'random_control'):
        return text.split('\n')[0]
    return text.split(' — ' if kind == 'other_version' else ': ')[0]


def mask(name):
    s = re.sub(r'\([^()]*\)|［[^］]*］|\[[^\]]*\]', '', name)
    s = re.sub(r'\([^()]*$', '', s)  # a bracket that the cut in the report left open
    s = re.sub(r'\s+', ' ', s).strip(' :,…').strip()
    if len(s) <= LIMIT:
        return s, False
    at = s.rfind(' ', 0, LIMIT + 1)
    return s[:at if at > LIMIT * .6 else LIMIT].rstrip(' ,·;:'), True


rows, report = [], collections.defaultdict(list)
for it in C.read_jsonl(sys.argv[1]):
    if it['type'] != 'solution_pair' or it['group'] != 'regular':
        continue
    raw = {s: name_of(it['payload'][s], it['kind'], s) for s in 'ab'}
    new = {s: mask(raw[s]) for s in 'ab'}
    if not new['a'][0] or not new['b'][0]:
        raise SystemExit('empty name: ' + it['id'])
    flip = C.rng('mask-side', it['id']).random() < .5
    one, two = ('b', 'a') if flip else ('a', 'b')
    rows.append({**it, 'id': 'masked_pair|' + it['id'].split('|', 1)[1], 'module': 'MA-04b', 'payload': {'a': new[one][0], 'b': new[two][0]},
                 'meta': {**it['meta'], 'pair_id': it['id'], 'swapped': flip, 'whole_names': 'yes' if not any(new[s][1] or raw[s].rstrip().endswith('…') or len(new[s][0]) < 30 for s in 'ab') else 'no'}})
    for s in 'ab':
        report[(it['kind'], 'first solution' if s == 'a' else 'second solution')].append((len(raw[s]), len(new[s][0]), new[s][1], raw[s].rstrip().endswith('…'), flip, len(it['payload'][s])))
C.write_jsonl(os.path.join(sys.argv[2], 'sample.jsonl'), rows)
q = lambda xs, p: round(C.percentile(sorted(xs), p), 1)
C.write_csv(os.path.join(sys.argv[2], 'mask_report.csv'), [
    {'kind': k, 'text': side, 'n': len(v), 'chars_shown_in_MA04_median': q([x[5] for x in v], .5), 'name_chars_median': q([x[0] for x in v], .5),
     'masked_chars_q1': q([x[1] for x in v], .25), 'masked_chars_median': q([x[1] for x in v], .5), 'masked_chars_q3': q([x[1] for x in v], .75),
     'cut_at_limit': sum(x[2] for x in v), 'already_cut_in_report': sum(x[3] for x in v), 'shown_as_b_first': sum(x[4] for x in v)} for (k, side), v in sorted(report.items())])
print('masked pairs', len(rows), dict(collections.Counter(r['kind'] for r in rows)))
