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
    head_of = lambda e: heads.get((e['refs'] or ['?'])[0]) or '?'
    parsed = {}
    for oid, text in sections.items():
        if '[entries]' in text:
            parsed[oid] = [(ref, (re.search(r'^  name: (.*)$', body, re.M) or ['', ''])[1].strip().strip('"'),
                            (re.search(r'^  principle: (.*)$', body, re.M) or ['', ''])[1].strip().strip('"'), squash(body.split('original:', 1)[-1]))
                           for ref, body in items(text, 'ref')]
    # A long list is reviewed in parts and the families of the parts are reviewed once more. Entries of
    # that second review carry the principle of their family; entries of the first review never do.
    levels = {oid: 2 if any(x[2] for x in es) else 1 for oid, es in parsed.items()}
    reviews, unmatched, unsure = {}, [], []
    by_id = {e['id']: e for e in entries}

    def pick(oid, ref, c, taken):
        c = [x for x in c if x not in taken] or c
        if len(c) > 1:
            unsure.append(oid + ':' + ref)
        return c[0] if c else None

    for oid in [o for o in parsed if levels[o] == 1]:
        m = {}
        for ref, name, _, orig in parsed[oid]:
            if name:
                c = names.get(squash(name), [])
                c = [e['id'] for e in c if orig.startswith(head_of(e))] or [e['id'] for e in c]
            else:
                c = [r for r, h in heads.items() if h and orig.startswith(h)]
                c = ['raw/' + r for r in ([r for r in c if r not in used] or c)]
            hit = pick(oid, ref, c, set(m.values()))
            if hit:
                m[ref] = hit
            else:
                unmatched.append(oid + ':' + ref)
        reviews[oid] = m
    # what the first reviews handed on: each family under its lead, and each entry no family names
    passed = []  # (target, principle, head of the lead's text)
    first = [o for o in reviews]
    text_of = lambda t: heads.get(t[4:], '?') if t.startswith('raw/') else head_of(by_id[t])
    for oid in first:
        m, said = reviews[oid], set()
        for i, f in enumerate(run.answers[oid].get('families') or []):
            lead = str(f.get('lead', ''))
            said.update(str(x) for x in [lead] + list(f.get('same') or []) + list(f.get('options') or []))
            if lead in m:
                passed.append(('family/%s/%d' % (oid, i), squash(f.get('principle', '')), text_of(m[lead])))
        passed += [(t, '', text_of(t)) for e, t in m.items() if e not in said]
    for oid in [o for o in parsed if levels[o] == 2]:
        m = {}
        for ref, _, principle, orig in parsed[oid]:
            c = [x for x in passed if orig.startswith(x[2])]
            c = [t for t, p, _ in c if p == squash(principle)] or [t for t, _, _ in c]
            hit = pick(oid, ref, c, set(m.values()))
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
    # ideas the grouping excluded and no review was shown, when every review's list is whole
    whole = bool(parsed) and all([x[0] for x in es] == ['E%d' % (i + 1) for i in range(len(es))] for es in parsed.values())
    texts = [x[3] for es in parsed.values() for x in es]
    gone = [r for r, why in set_aside(run).items() if whole and why.startswith('excluded') and r not in used and heads.get(r) and not any(t.startswith(heads[r]) for t in texts)]
    res = {'question': run.question, 'run': run.label,
           'idea_numbering': {'refs_seen': idea_seen, 'refs_matching_rule': idea_hit, 'not_matching': sorted(set(wrong), key=natural),
                              'raw_ideas_in_answers': len(raw)},
           'levels': levels, 'reviews': reviews, 'entries_not_matched': unmatched, 'entries_with_two_candidates': unsure,
           'entries_shown': {o: [x[0] for x in es] for o, es in parsed.items()}, 'lists_whole': whole, 'excluded_and_not_shown': sorted(gone, key=natural), 'unique_ids': uids}
    write_json(out, res)
    print('%s %s: U refs %d/%d match the numbering rule; E refs matched %d, not matched %d; unique ids listed %d' % (
        run.question, run.label, idea_hit, idea_seen, sum(map(len, reviews.values())), len(unmatched), len(uids)))


if __name__ == '__main__':
    main()
