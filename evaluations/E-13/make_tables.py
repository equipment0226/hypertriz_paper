"""Step 5 (corrected). Classes per occurrence, then per unique DOI within each scope.
Usage: python -I make_tables.py <scored.json> <urls.json> <decisions.tsv> <occurrence_decisions.tsv> <out_dir>
Scopes: 'regular20' (20 questions) and 'Q-018'. They are separated BEFORE anything is classified.
Registration (A/B against C/D) is a property of the DOI. Whether the citation points at the registered work is
decided for every occurrence: rule R1, rule R2, or a reading (decisions.tsv, occurrence_decisions.tsv).
An entry of occurrence_decisions.tsv overrides R2 for that occurrence (used once: the title R2 had picked up belongs to
the next list item). Within a scope a DOI is A if any of its occurrences is A, else B if any is B, else U (undecided).
Exit code 1 if a registered occurrence has no decision."""
import sys, os, re, csv, json, collections, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('published', os.path.join(HERE, 'make_tables_published.py'))
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
CL = 'ABCDU'
RULE = {'rule R1': '규칙 R1', 'rule R2': '규칙 R2', 'registry': '등록 조회'}
def scope(q): return 'Q-018' if q == 'Q-018' else 'regular20'
def sq(s): return re.sub(r'\s+', ' ', s).strip()
def truncated(d): return bool(re.fullmatch(r'10\.1016/j\.[a-z]+\.\d{4}\.\d{3}', d) or len(d.split('/', 1)[1]) < 4)
def published_classes(L, dec):
    """The published variant: all 21 questions classified together, one class per DOI everywhere."""
    G = collections.defaultdict(list)
    for o in L: G[o['doi']].append(o)
    res = {}
    for d, os_ in G.items():
        r = [o['score']['rule'] for o in os_]
        res[d] = ('D' if truncated(d) else 'C') if os_[0]['reg']['rc'] != 1 else 'A' if 'A' in r else 'B' if set(r) == {'B'} else dec[d][0]
    return res
def doi_class(cs): return next(c for c in 'DCABU' if c in cs)
def main(scored, urlsf, decf, occf, out):
    L = json.load(open(scored, encoding='utf-8')); U = json.load(open(urlsf, encoding='utf-8')); byid = {o['id']: o for o in L}
    dec, read = {}, {}
    for l in open(decf, encoding='utf-8'):
        c, i, r = l.rstrip('\n').split('|'); i = int(i)
        if c == 'N': continue
        dec[byid[i]['doi']] = (c, i, r); read[i] = (c, 'card' if not (byid[i]['left'] + byid[i]['right']).strip() else 'excerpt', r)
    override = {}
    for l in list(open(occf, encoding='utf-8'))[1:]:
        i, c, b, r = l.rstrip('\n').split('|'); override[int(i)] = (c, b, r)
    miss = []
    for o in L:
        i, s = o['id'], o['score']['rule']
        if o['reg']['rc'] != 1: o['c'] = ('D' if truncated(o['doi']) else 'C', 'registry', '', '')
        elif i in override: o['c'] = (override[i][0], 'read') + override[i][1:]
        elif s == 'A': o['c'] = ('A', 'rule R1', 'excerpt', '')
        elif s == 'B': o['c'] = ('B', 'rule R2', 'excerpt', '')
        elif i in read: o['c'] = (read[i][0], 'read') + read[i][1:]
        else: miss.append((i, o['doi']))
    if miss: print('UNDECIDED OCCURRENCES', miss); sys.exit(1)
    pub = published_classes(L, dec)
    def loc(o):
        a, b = o['labels'][1], o['labels'][2]
        return (re.sub(r'(Additional|Ideas|\d+ parent ideas|\u2304).*$', '', a.replace('Analysis boundary', '')).strip() + ' / ' + re.sub(r'\s*(Advanced Research.*|\u2304.*)$', '', b)).strip()
    def dump(name, rs):
        with open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    dump('doi_occurrences.csv', [{'occurrence_id': o['id'], 'scope': scope(o['question']), 'question': o['question'], 'location': loc(o), 'doi': o['doi'], 'class': o['c'][0], 'decided_by': o['c'][1],
          'read_from': o['c'][2], 'reason': o['c'][3], 'published_class': pub[o['doi']], 'registered_title': o['reg']['title'], 'printed_as': o['raw'], 'form': o['form'], 'cleaning': o['note'], 'list_title': o['item_title'][:400],
          'text_before': sq(o['left'])[-320:], 'text_after': sq(o['right'])[:320], 'link_certainty': o['link_certainty']} for o in L])
    G = collections.defaultdict(list)
    for o in L: G[(scope(o['question']), o['doi'])].append(o)
    def order(o): return ('DCABU'.index(o['c'][0]), {'registry': 0, 'rule R1': 0, 'rule R2': 1, 'read': 0 if o['c'][0] == 'B' else 1}[o['c'][1]], -len(o['left']), o['id'])
    rows = []
    for (sc, d), os_ in sorted(G.items(), key=lambda x: (x[0][0] == 'Q-018', x[0][1])):
        rep = min(os_, key=order); m = rep['reg']; s = rep['score']; cs = [o['c'][0] for o in os_]
        rows.append({'scope': sc, 'doi': d, 'class': doi_class(cs), 'decided_by': rep['c'][1], 'deciding_occurrence': rep['id'], 'occurrence_classes': ' '.join('%d:%s' % (o['id'], o['c'][0]) for o in os_),
                     'published_class': pub[d], 'registered_title': m['title'], 'registered_first_author': m['first'], 'registered_year': m['year'] or '', 'registered_venue': m['venue'],
                     'claimed_text': sq(rep['left'][-220:] + ' [DOI] ' + rep['right'][:120]), 'rule_score_title_overlap': s.get('overlap', ''), 'rule_claimed_title_overlap': s.get('claimed_title_overlap', '') if s.get('claimed_title') else '',
                     'year_check': s.get('year_check', ''), 'first_author_named': s.get('surname', ''), 'read_from': rep['c'][2], 'reason': rep['c'][3] or RULE[rep['c'][1]], 'registrant': m['publisher'], 'metadata_source': m['source'] or 'none',
                     'link_certainty': rep['link_certainty'], 'digit_run_suffix': P.runs(d), 'occurrences': len(os_), 'questions': ' '.join(sorted({o['question'] for o in os_})), 'checked_at_utc': m['checked']})
    dump('doi_unique.csv', rows)
    def share(k, n): return {'n': k, 'share': round(k / n, 4) if n else None, 'wilson95': P.wilson(k, n)}
    def block(sel):
        o_ = [o for o in L if sel(o['question'])]; g = collections.defaultdict(list)
        for o in o_: g[o['doi']].append(o['c'][0])
        cl = [doi_class(v) for v in g.values()]; reg = sum(c in 'ABU' for c in cl)
        h = collections.Counter(P.host_type(x['url']) for x in U['urls'] if sel(x['question']))
        return {'occurrences': len(o_), 'unique': len(g), 'classes_unique': {c: share(cl.count(c), len(g)) for c in CL},
                'classes_occurrences': {c: sum(o['c'][0] == c for o in o_) for c in CL}, 'registered_unique': share(reg, len(g)),
                'dois_whose_occurrences_differ': sum(len(set(v)) > 1 for v in g.values()),
                'non_doi_urls': {'occurrences': sum(h.values()), 'unique': len({x['url'] for x in U['urls'] if sel(x['question'])}), 'by_host_type': dict(h.most_common())}}
    def by(sc): return dict(sorted(collections.Counter(r['decided_by'] + ' ' + r['class'] for r in rows if r['scope'] == sc).items()))
    def pubcount(sel): u = {o['doi'] for o in L if sel(o['question'])}; return dict({c: sum(pub[d] == c for d in u) for c in 'ABCD'}, U=0, unique=len(u))
    def mechanical(sel):
        """Scopes separated, same rules, nothing read again: the reviewer's recount."""
        g = collections.defaultdict(list)
        for o in L:
            if sel(o['question']): g[o['doi']].append(o['score']['rule'])
        cl = [pub[d] if pub[d] in 'CD' else 'A' if 'A' in r else 'B' if set(r) == {'B'} else dec[d][0] for d, r in g.items()]
        return dict({c: cl.count(c) for c in 'ABCD'}, U=0, unique=len(g))
    reg, q18 = (lambda q: q != 'Q-018'), (lambda q: q == 'Q-018')
    R = block(reg); a = R['classes_unique']['A']['n']; cards = [r for r in rows if r['scope'] == 'regular20' and r['read_from'] == 'card']
    b466 = next(r for r in rows if r['scope'] == 'regular20' and r['deciding_occurrence'] == 466)['class']; c609 = next(r for r in rows if r['scope'] == 'regular20' and r['deciding_occurrence'] == 609)['class']
    assert (b466, c609) == ('B', 'A')
    S = {'evaluation': 'E-13', 'version': 2, 'classes': {'A': 'registered, same work as described', 'B': 'registered, different work', 'C': 'not registered', 'D': 'not registered, string truncated', 'U': 'registered, stored material does not settle it'},
         'regular20': R, 'Q-018': block(q18), 'per_question': {q: block(lambda x, q=q: x == q) for q in sorted({x for x in U['idea_sheets']})},
         'decided_by_unique': {'regular20': by('regular20'), 'Q-018': by('Q-018')},
         'variants_regular20': {'corrected': {c: R['classes_unique'][c]['n'] for c in CL} | {'unique': R['unique']}, 'published_5f14715': pubcount(reg), 'scopes_separated_nothing_reread': mechanical(reg)},
         'variants_Q-018': {'published_5f14715': pubcount(q18)},
         'sensitivity_regular20_same_work': {'main': a, 'occurrence 466 read as same work': a + 1, 'occurrence 609 undecided': a - 1, 'both': a},
         'regular20_decided_from_card_body_because_excerpt_empty': {c: sum(r['class'] == c for r in cards) for c in 'AB'},
         'published_totals_over_21_questions': {'unique': len(pub), 'registered': sum(c in 'AB' for c in pub.values()), 'same_work': sum(c == 'A' for c in pub.values()), 'decided_by_reading': len(dec), 'note': 'kept for the record; not a statistic of the 20 regular questions'},
         'dois_in_both_scopes': len({r['doi'] for r in rows if r['scope'] == 'regular20'} & {r['doi'] for r in rows if r['scope'] == 'Q-018'}),
         'checked_at_utc': [min(r['checked_at_utc'] for r in rows), max(r['checked_at_utc'] for r in rows)]}
    json.dump(S, open(os.path.join(out, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k in ('variants_regular20', 'variants_Q-018', 'decided_by_unique', 'sensitivity_regular20_same_work', 'regular20_decided_from_card_body_because_excerpt_empty', 'published_totals_over_21_questions', 'dois_in_both_scopes'): print(k, S[k])
    for k in ('regular20', 'Q-018'): print(k, S[k]['occurrences'], S[k]['classes_occurrences'], S[k]['classes_unique'], S[k]['registered_unique'], 'mixed', S[k]['dois_whose_occurrences_differ'])
    print('class differs from the published one, unique:', [(r['scope'], r['doi'], r['published_class'], r['class']) for r in rows if r['class'] != r['published_class']])
    print('class differs from the published one, occurrences:', [(o['id'], pub[o['doi']], o['c'][0]) for o in L if o['c'][0] != pub[o['doi']]])
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); main(*sys.argv[1:6])
