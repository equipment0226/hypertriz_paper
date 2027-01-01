"""One record per merged unique solution of a collected run.

usage: python -I extract_solutions.py <collected run dir> <out.jsonl> [--refs refs.json]

--refs: output of build_refs.py. Needed when a run had more than one merge-review order,
because the answers alone do not say which first-stage entries each review was shown.
Without it, a single review is resolved by rule; several reviews fall back to the
first-stage groups and the records say so (merge_stage = first_stage_group).
A summary goes to <out>.summary.json and the way of every raw idea to <out>.coverage.csv
(the ideas themselves to <out>.raw.jsonl, for the lock of the judging batches).

What happens to a raw idea or an entry that does not fit:
  - an entry no family names stays a solution of its own, as the server keeps it;
  - an entry named by two families stays in the first;
  - an idea named in two first-stage groups stays in the first, as on the server; if it still ends up in
    two solutions it is listed as several;
  - a family whose entries are all in earlier families gives no solution (the server drops it too);
  - a review entry that cannot be matched is left out; its family goes on with its next member, and
    a family without any matched member gives no solution;
  - an entry number a family names although the review's whole list never had it points to nothing and is
    passed over (named_but_never_listed in the summary);
  - a text that stands where the grouping answer should name an idea number names no idea and is passed over;
  - an idea the grouping answer excluded, and that no later review list holds, is 'excluded in grouping';
  - an idea no solution holds is listed as missing for any other reason.
<out>.offered.csv says for each solution whether the server offered it when research was chosen. It does
not offer a solution whose ideas were all left unassigned or excluded as insufficient by the grouping (an idea excluded for
a constraint but shown to the review counts like any other). Such a solution
stays in the records, because the review kept it as a principle; the analysis can leave it out.
Any unmatched entry, lost family or missing idea sets resolved to false in the summary, and
build_all.py then holds the question.
"""
import argparse
import collections
import os
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa

KNOWN = '알려진 해법 모으기'
LATER = [('다른 분야 해법 찾기', 'child_reviews', ('application',)),
         ('과학효과 적용', 'child_reviews', ('application', 'calculation')),
         ('심층 연구', 'child_research', ('refined_solution', 'implementation', 'resource_connections', 'conditions'))]


def origin(ideas, added, ideation_only=False):
    """original / added / both. The known-solutions stage runs once per scope, not per local
    problem, and carries the scope's own id, so it counts as original unless ideation_only."""
    if ideation_only:
        ideas = [r for r in ideas if r['track'] != KNOWN]
    kinds = {'added' if r['row'] in added else 'original' for r in ideas}
    return 'both' if len(kinds) == 2 else (kinds.pop() if kinds else ('known_only' if ideation_only else 'unknown'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('run_dir')
    ap.add_argument('out')
    ap.add_argument('--refs')
    a = ap.parse_args()
    run = Run(a.run_dir)
    refs = read_json(a.refs) if a.refs else None
    if refs and (refs['question'], refs['run']) != (run.question, run.label):
        sys.exit('refs file is for %s %s, run is %s %s' % (refs['question'], refs['run'], run.question, run.label))
    raw = {r['ref']: r for r in raw_ideas(run)}
    entries, used = group_entries(run)
    rows = added_rows(run)
    added = {x for v in rows.values() for x in v['added']}
    notes = []
    if not entries:
        write_jsonl(a.out, [])
        write_json(a.out + '.summary.json', {'question': run.question, 'run': run.label, 'solutions': 0,
                                             'raw_ideas': len(raw), 'notes': ['no grouping answer yet']})
        print('%s %s: no grouping answer yet, 0 solutions' % (run.question, run.label))
        return
    unknown = sorted({x for e in entries for x in e['refs'] + e['partial'] if x not in raw}, key=natural)
    if unknown:
        notes.append('refs that no collected idea answers to: %s' % ', '.join(unknown))
    left = [r for r in raw.values() if r['ref'] not in used]
    singles = [{'id': 'raw/' + r['ref'], 'name': first_sentence(r['item'].get('idea')), 'intervention': '', 'path': '',
                'refs': [r['ref']], 'partial': [], 'ungrouped': True} for r in left]
    pool = {e['id']: e for e in entries + singles}
    for r in raw.values():  # a review may list an idea on its own although a group names it too
        pool.setdefault('raw/' + r['ref'], {'id': 'raw/' + r['ref'], 'name': first_sentence(r['item'].get('idea')), 'intervention': '', 'path': '',
                                            'refs': [r['ref']], 'partial': [], 'ungrouped': True})

    # which entries each review saw, in order
    reviews = [(o, x) for o, x in run.of(GROUP_STAGE) if 'families' in x]
    table, source, levels = {}, None, {}
    unresolved, lost, phantom = [], 0, []
    if reviews and refs and all(o in refs['reviews'] for o, _ in reviews):
        table, source = {o: refs['reviews'][o] for o, _ in reviews}, 'transcript'
        levels = refs.get('levels') or {}
        unresolved = list(refs.get('entries_not_matched') or [])
        if refs.get('entries_with_two_candidates'):
            notes.append('review entries with two equal candidates (first taken): %s' % refs['entries_with_two_candidates'])
    elif len(reviews) == 1:
        table = {reviews[0][0]: {'E%d' % (i + 1): e['id'] for i, e in enumerate(entries + singles)}}
        source = 'rule'
    families = []
    if table:
        stage = 'merge_review'
        made = {}

        def versions(target):
            """The versions behind one entry: an entry of the grouping, or a family of a first review."""
            return [list(v) for v in made[target]['versions']] if target.startswith('family/') else [[pool[target]]]

        for level in (1, 2):
            todo = [(o, x) for o, x in reviews if levels.get(o, 1) == level]
            if not todo:
                continue
            now, handed = [], set()
            for oid, ans in todo:
                t, taken = {e: x for e, x in table[oid].items() if not x.startswith('family/') or x in made}, set()
                handed.update(t.values())
                for i, f in enumerate(ans.get('families') or []):
                    lead = str(f.get('lead', ''))
                    same, opts = ([str(x) for x in f.get(k) or []] for k in ('same', 'options'))
                    miss = [x for x in [lead] + same + opts if x not in t]
                    if source == 'transcript' and refs.get('lists_whole'):
                        phantom += [oid + ':' + x for x in miss if x not in refs['entries_shown'][oid]]
                        miss = [x for x in miss if x in refs['entries_shown'][oid]]
                    unresolved += [oid + ':' + x for x in miss if oid + ':' + x not in unresolved]
                    dup = [x for x in dict.fromkeys([lead] + same + opts) if x in taken]
                    if dup:
                        notes.append('%s: entries used in two families (kept in the first): %s' % (oid, dup))
                    alike = [x for x in dict.fromkeys([lead] + same) if x in t and x not in taken]
                    apart = [x for x in dict.fromkeys(opts) if x in t and x not in taken and x not in alike]
                    if not alike and not apart:
                        lost += bool(miss)
                        notes.append('%s: family %d gives no solution, %s' % (oid, i + 1, 'its entries cannot be matched' if miss else 'its entries are all in earlier families'))
                        continue
                    if lead not in alike:
                        notes.append('%s: family %d goes on without its lead' % (oid, i + 1))
                    taken.update(alike + apart)
                    vs, rest = [[]], []
                    for x in alike:  # the same solution: first versions are merged, further ones stay apart
                        v = versions(t[x])
                        vs[0] += v[0]
                        rest += v[1:]
                    vs = [v for v in vs + rest if v]
                    for x in apart:
                        vs += versions(t[x])
                    fam = {'principle': f.get('principle', ''), 'reviewed': True, 'versions': vs}
                    made['family/%s/%d' % (oid, i)] = fam
                    now.append(fam)
                # the server keeps an entry the review did not mention as a solution of its own
                for e, target in sorted(t.items(), key=lambda x: natural(x[0])):
                    if e not in taken:
                        now.append(made[target] if target.startswith('family/') else {'principle': '', 'reviewed': False, 'versions': [[pool[target]]]})
            if level == 2:  # what the second review was not shown stays as the first left it
                shown = [id(made[x]) for x in handed if x.startswith('family/')]
                alone = {x for x in handed if not x.startswith('family/')}
                kept = [f for f in families if id(f) not in shown and not (not f['reviewed'] and f['versions'][0][0]['id'] in alone)]
                if kept:
                    notes.append('%d families of the first reviews were not in the second review' % len(kept))
                now += kept
            families = now
    else:
        stage = 'first_stage_group'
        notes.append('merge review %s; records are the first-stage groups' % (
            'needs --refs (%d review orders)' % len(reviews) if reviews else 'missing'))
        by = collections.OrderedDict()
        for e in entries:
            by.setdefault(e['id'].rsplit('/', 1)[0], []).append(e)
        families = [{'principle': v[0]['intervention'], 'reviewed': False, 'versions': [v]} for v in by.values()]
        families += [{'principle': '', 'reviewed': False, 'versions': [[e]]} for e in singles]

    picks = [x for _, x in run.of(PICK_STAGE)]
    selected = [str(s) for x in picks for s in x.get('selected') or []]
    later = collections.defaultdict(list)
    for st, field, keys in LATER:
        for oid, ans in run.of(st):
            uid = oid.split('~')[0]
            for c in ans.get(field) or []:
                if isinstance(c, dict):
                    later[uid].append({'stage': st, 'version': str(c.get('child_id', '')).split('-')[-1],
                                       **{k: c[k] for k in keys if c.get(k)}})

    count, out = collections.Counter(), []
    for f in families:
        vers = []
        for v in f['versions']:
            rr = []
            for e in v:
                rr += [x for x in e['refs'] + e['partial'] if x not in rr]
            lead = v[0]
            rep = next((raw[x] for x in lead['refs'] if x in raw), None)
            vers.append({'title': lead['name'], 'intervention': lead['intervention'], 'mechanism': lead['path'],
                         'implementation': rep['item'].get('idea', '') if rep else '', 'refs': rr,
                         'representative_ref': rep['ref'] if rep else '',
                         'rows': sorted({raw[x]['row'] for x in rr if x in raw}, key=row_key),
                         'origin': origin([raw[x] for x in rr if x in raw], added),
                         'origin_ideation': origin([raw[x] for x in rr if x in raw], added, True)})
        refs_all = []
        for v in vers:
            refs_all += [x for x in v['refs'] if x not in refs_all]
        known = [raw[x] for x in refs_all if x in raw]
        row = next((raw[x]['row'] for x in vers[0]['refs'] if x in raw), 'S0')
        count[row] += 1
        uid = '%s-U%d' % (row, count[row])
        out.append({
            'question': run.question, 'run': run.label, 'solution_id': uid if stage == 'merge_review' else 'G%d' % (len(out) + 1),
            'merge_stage': stage, 'reference_source': source or 'none', 'mentioned_in_review': f['reviewed'],
            'title': vers[0]['title'], 'principle': f['principle'], 'mechanism': vers[0]['mechanism'],
            'implementation': vers[0]['implementation'],
            'tracks': dict(collections.Counter(r['track'] for r in known)),
            'rows': [{'row': k, 'kind': 'added' if k in added else 'original', 'ideas': n}
                     for k, n in sorted(collections.Counter(r['row'] for r in known).items(), key=lambda x: row_key(x[0]))],
            'origin': origin(known, added), 'origin_ideation': origin(known, added, True),
            'raw_idea_count': len(refs_all), 'raw_refs': refs_all,
            'versions': vers,
            'selected_for_research': (uid in selected) if picks and stage == 'merge_review' else None,
            'later': later.get(uid, []) if stage == 'merge_review' else []})

    # where every raw idea went
    where, cover = collections.defaultdict(list), []
    for r in out:
        for x in r['raw_refs']:
            where[x].append(r['solution_id'])
    alone = {x['ref'] for x in left}
    gone = set((refs or {}).get('excluded_and_not_shown') or []) if stage == 'merge_review' else set()
    for k, r in raw.items():
        n = len(where[k])
        cover.append({'ref': k, 'track': r['track'], 'row': r['row'], 'status': 'excluded in grouping' if not n and k in gone else 'missing' if not n else 'several' if n > 1 else 'not grouped' if k in alone else 'merged',
                      'solutions': ' '.join(where[k])})
    write_jsonl(a.out + '.raw.jsonl', [{k: r[k] for k in ('ref', 'order', 'index', 'track', 'row', 'item')} for r in raw.values()])
    write_csv(a.out + '.coverage.csv', cover, ['ref', 'track', 'row', 'status', 'solutions'])
    status = collections.Counter(c['status'] for c in cover)

    # which solutions the server offered: numbered without the ones it leaves out
    aside = {k: v for k, v in set_aside(run).items() if v in ('unassigned', 'excluded: insufficient')}
    turn, offered = collections.Counter(), []
    for r in out:
        kept = not r['raw_refs'] or not all(x in aside and x not in used for x in r['raw_refs'])
        row = r['solution_id'].rsplit('-U', 1)[0]
        turn[row] += kept
        offered.append({'solution_id': r['solution_id'], 'offered': int(kept), 'server_id': '%s-U%d' % (row, turn[row]) if kept else '',
                        'why_not': '' if kept else '; '.join(sorted({aside[x] for x in r['raw_refs']}))})
    agree = None
    if refs and refs.get('unique_ids') and stage == 'merge_review':
        ours = {o['server_id']: r for o, r in zip(offered, out) if o['offered']}
        theirs = {u['unique_id']: u for u in refs['unique_ids']}
        same_as = lambda k: k in ours and squash(ours[k]['title'])[:40] == theirs[k]['title_key'][:40] and ours[k]['raw_idea_count'] == theirs[k]['raw_ideas']
        agree = {'listed_by_server': len(theirs), 'ours': len(ours), 'same_id_title_and_count': sum(map(same_as, theirs)), 'differ': sorted({k for k in theirs if not same_as(k)} | set(ours) - set(theirs), key=natural)}
    write_csv(a.out + '.offered.csv', offered, ['solution_id', 'offered', 'server_id', 'why_not'])

    # checks
    ids = {r['solution_id'] for r in out}
    checks = {'selected_ids_not_found': [x for x in selected if x not in ids] if stage == 'merge_review' else selected,
              'rows_without_expansion_answer': sorted({x['row'] for r in out for x in r['rows']
                                                       if x['row'] not in added and '-IFR' in x['row']}, key=natural)}
    if refs and refs.get('unique_ids') and stage == 'merge_review':
        want = {u['unique_id']: u for u in refs['unique_ids']}
        good = [r for r in out if r['solution_id'] in want
                and squash(r['title'])[:40] == want[r['solution_id']]['title_key'][:40]]
        checks['unique_ids_listed_by_server'] = len(want)
        checks['unique_ids_and_titles_matching'] = len(good)
        checks['raw_idea_count_matching'] = sum(want[r['solution_id']]['raw_ideas'] == r['raw_idea_count'] for r in good)
    filled = {k: sum(bool(r[k]) for r in out) for k in ('title', 'principle', 'mechanism', 'implementation', 'rows', 'tracks', 'later')}
    summary = {'question': run.question, 'run': run.label, 'merge_stage': stage, 'reference_source': source or 'none',
               'solutions': len(out), 'versions': sum(len(r['versions']) for r in out), 'raw_ideas': len(raw),
               'coverage': {k: status.get(k, 0) for k in ('merged', 'not grouped', 'several', 'missing', 'excluded in grouping')},
               'elements_without_text': blank_ideas(run), 'named_but_never_listed': phantom, 'texts_in_place_of_refs': len(not_refs(run)), 'offered_check': agree,
               'unresolved_entries': unresolved, 'families_lost': lost, 'refs_without_idea': unknown,
               'resolved': not (unresolved or lost or status.get('missing') or unknown or stage != 'merge_review'),
               'raw_ideas_covered': len({x for r in out for x in r['raw_refs']}), 'fields_filled': filled,
               'origin': dict(collections.Counter(r['origin'] for r in out)),
               'origin_ideation': dict(collections.Counter(r['origin_ideation'] for r in out)),
               'selected_for_research': sum(r['selected_for_research'] is True for r in out),
               'later_stage_records': dict(collections.Counter(x['stage'] for r in out for x in r['later'])),
               'local_problems': {'original': sum(v['original'] for v in rows.values()), 'added': len(added)},
               'checks': checks, 'notes': notes}
    write_jsonl(a.out, out)
    write_json(a.out + '.summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
