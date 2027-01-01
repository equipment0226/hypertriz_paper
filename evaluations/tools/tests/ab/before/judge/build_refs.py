"""Read the local session transcripts of a run and write which raw idea each U ref, which
first-stage entry each E ref and which merged solution each unique id points to.

usage: python -I build_refs.py <session dir> <collected run dir> <out refs.json>

Only ids and match counts are written. No text of the server's bundles is copied, so the
output can be published; the transcripts cannot.
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa


def tool_texts(session):
    files = sorted(glob.glob(os.path.join(glob.escape(session), 'subagents', '*.jsonl')))
    for p in files + [os.path.join(session, 'main.jsonl')]:
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get('type') != 'user':
                    continue
                c = (r.get('message') or {}).get('content')
                for b in c if isinstance(c, list) else []:
                    if b.get('type') == 'tool_result':
                        t = b.get('content')
                        if isinstance(t, list):
                            t = '\n'.join(x.get('text', '') for x in t if isinstance(x, dict))
                        yield t or ''


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    session, folder, out = sys.argv[1:]
    run = Run(folder)
    group_orders = {o for o, _ in run.of(GROUP_STAGE)}
    picks = {o for o, _ in run.of(PICK_STAGE)}
    sections = {}
    for t in tool_texts(session):
        for m in re.finditer(r'^## 주문 (\S+)[^\n]*\n(.*?)(?=^## |\Z)', t, re.M | re.S):
            if (m[1] in group_orders or m[1] in picks) and len(m[2]) > len(sections.get(m[1], '')):
                sections[m[1]] = m[2]

    def items(text, label):
        # short entries are printed on one line: - {ref: E1, original: ...}
        text = re.sub(r'^- \{(%s: \S+?), (.*)\}\s*$' % label, lambda m: '- %s\n  %s' % (
            m[1], re.sub(r', (name|path|original|idea|title|scope_id|principle|mechanism|applied_methods|key_risk|original_ideas): ',
                         r'\n  \1: ', m[2])), text, flags=re.M)
        return re.findall(r'^- %s: (\S+)\n(.*?)(?=^- %s: |\Z)' % (label, label), text, re.M | re.S)

    raw = raw_ideas(run)
    by_ref = {r['ref']: r for r in raw}
    idea_hit = idea_seen = 0
    wrong = []
    for oid, text in sections.items():
        if '[ideas]' not in text:
            continue
        for ref, body in items(text, 'ref'):
            idea_seen += 1
            want = squash(by_ref.get(ref, {}).get('item', {}).get('idea', ''))[:60]
            if want and want in squash(body):
                idea_hit += 1
            else:
                wrong.append(ref)

    entries, used = group_entries(run)
    names = collections.defaultdict(list)
    for e in entries:
        names[squash(e['intervention'] + e['name'])].append(e)
        if squash(e['intervention']) == squash(e['name']):  # the server prints such a name once
            names[squash(e['name'])].append(e)
    heads = {r['ref']: squash(r['item'].get('idea', ''))[:60] for r in raw}
    reviews, unmatched = {}, []
    for oid, text in sections.items():
        if '[entries]' not in text:
            continue
        m = {}
        for ref, body in items(text, 'ref'):
            name = re.search(r'^  name: (.*)$', body, re.M)
            orig = squash(body.split('original:', 1)[-1])
            if name:
                n = name[1].strip().strip('"')
                c = names.get(squash(n), [])
                if len(c) > 1:
                    c = [e for e in c if e['refs'] and orig.startswith(heads.get(e['refs'][0], '?'))] or c
                hit = c[0]['id'] if c else None
            else:
                c = [r for r, h in heads.items() if h and orig.startswith(h) and r not in used]
                c = c or [r for r, h in heads.items() if h and orig.startswith(h)]
                hit = 'raw/' + c[0] if c else None
            if hit:
                m[ref] = hit
            else:
                unmatched.append(oid + ':' + ref)
        reviews[oid] = m
    uids = []
    for oid in picks:
        for uid, body in items(sections.get(oid, ''), 'unique_id'):
            g = lambda k: (re.search(r'^  %s: (.*)$' % k, body, re.M) or ['', ''])[1].strip().strip('"')
            uids.append({'unique_id': uid, 'title_key': squash(g('title'))[:40], 'raw_ideas': int(g('original_ideas') or 0)})
    res = {'question': run.question, 'run': run.label,
           'idea_numbering': {'refs_seen': idea_seen, 'refs_matching_rule': idea_hit, 'not_matching': sorted(set(wrong), key=natural),
                              'raw_ideas_in_answers': len(raw)},
           'reviews': reviews, 'entries_not_matched': unmatched, 'unique_ids': uids}
    write_json(out, res)
    print('%s %s: U refs %d/%d match the numbering rule; E refs matched %d, not matched %d; unique ids listed %d' % (
        run.question, run.label, idea_hit, idea_seen, sum(map(len, reviews.values())), len(unmatched), len(uids)))


if __name__ == '__main__':
    main()
