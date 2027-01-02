"""Extract the items to judge from the 21 stored runs. Reads only; writes JSONL and count tables.
usage: python -I extract_reports.py <evidence repo> <out dir>
Writes <out>/items/MA-0X.jsonl, <out>/contexts.json, <out>/tables/inventory_counts.csv, <out>/tables/order_check.csv
Item fields: id, module, type, kind (hidden from the judge), q, payload (shown to the judge), meta (hidden).
"""
import collections
import csv
import itertools
import os
import re
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

repo, out = sys.argv[1], sys.argv[2]
S = C.strip_tags
GENERIC = re.compile(r'\s*\((?:출처를 찾아보지 않은 )?일반 지식\)\s*$')
PLAN_CHARS = 1200


def parts(dd):
    return [x for x in (S(p) for p in re.split(r'<div class="hx-field-continuation">', dd)) if x]


def cut(s, n):
    """Cut at a sentence end when there is one in the last third."""
    if len(s) <= n:
        return s
    head = s[:n]
    at = max(head.rfind('. '), head.rfind('다.'))
    return (head[:at + 2] if at > n * 2 / 3 else head).strip() + ' (뒤 생략)'


def contexts():
    rows = C.read_xlsx(os.path.join(repo, 'total evalset.xlsx'))['평가셋']
    res = {}
    for r in rows[1:]:
        q = re.sub(r'^Q(\d{3})$', r'Q-\1', r.get('A', ''))
        text = re.sub(r'^\s*\[test\]\s*', '', r.get('D', ''), flags=re.I).strip()
        res[q] = {'question': text, 'fixed': r.get('F', '').strip() or '(따로 적힌 고정 조건 없음)',
                  'changeable': r.get('E', '').strip() or '(따로 적힌 것 없음)'}
    return res


def parse(q):
    t = open(os.path.join(repo, q, q + '_totalreport.html'), encoding='utf-8', errors='replace').read()
    b = t[t.find('<body'):]
    top = b[b.find('hx-original-question'):b.find('summary-bottom')]
    facts = {S(k): v for k, v in re.findall(r'<div><dt>(.*?)</dt>(.*?)</div>', top, re.S)}
    dds = lambda key: [S(x) for x in re.findall(r'<dd[^>]*>(.*?)</dd>', facts.get(key, ''), re.S)]
    problems = [(S(x), 'not solved separately' not in rest) for x, rest in
                re.findall(r'<dd><span[^>]*>(.*?)</span>(.*?)</dd>', facts.get('Problem', ''), re.S)]
    summ = b[b.find('class="hx-summary"'):b.find('hx-problem-stack')]
    links = {m.group(1): re.findall(r'#hx-idea-(\d+)', m.group(2)) for m in
             re.finditer(r'<section class="hx-summary-block hx-summary-(\w+)"(.*?)(?=<section class="hx-summary-block|$)', summ, re.S)}
    m = re.search(r'(?:원 아이디어|Original ideas)(?:\s|<[^>]+>)*([\d,]+)', b)
    run = {'q': q, 'objective': dds('Objective'), 'problems': problems, 'conditions': dds('Conditions to Keep'),
           'assumptions': dds('Shared Assumptions'), 'raw_ideas': int(m.group(1).replace(',', '')) if m else None, 'solutions': []}
    lanes, anchor = {}, {}
    for pi, pc in enumerate(re.split(r'<details class="hx-problem-card"', b)[1:]):
        lane = re.search(r'data-report-category="(\w+)"', pc).group(1)
        title = S(re.search(r'PROBLEM · Perspective</span><strong>(.*?)</strong>', pc, re.S).group(1))
        lanes[title] = lane
        place = 0
        for si, sc in enumerate(re.split(r'<details class="hx-scope-card"', pc)[1:]):
            h = re.search(r'Analysis boundary</span><strong>(.*?)</strong>(?:<small class="hx-branch-label">(.*?)</small>)?', sc, re.S)
            level, name = re.match(r'(SUPER|TARGET|SUB)\s*·\s*(.*)', S(h.group(1)), re.S).groups()
            branch = S(h.group(2) or '')
            for ci, c in enumerate(re.split(r'<details class="hx-child-card"', sc)[1:]):
                cid = re.search(r'data-child-id="([^"]+)"', c).group(1)
                a = re.search(r'id="hx-idea-(\d+)"', c[:400])
                if a:
                    anchor[a.group(1)] = cid
                f = collections.defaultdict(list)
                for lab, dd in re.findall(r'<dt class="hx-clean-label">(.*?)</dt><dd class="hx-clean-value">(.*?)</dd>', c, re.S):
                    f[S(lab)] += parts(dd)
                plan = c.split('data-report-section="Implementation Plan"', 1)
                plan = S(' '.join(re.findall(r'<div class="hx-flat-part">(.*?)</div>', plan[1].split('</details>')[0], re.S))) if len(plan) > 1 else ''
                row = re.sub(r'-U\d+-C\d+$', '', cid)
                k = re.search(r'IFR(\d+)', branch)
                run['solutions'].append({
                    'cid': cid, 'title': S(re.search(r'CHILD IDEA \d+</span><strong>(.*?)</strong>', c, re.S).group(1)),
                    'row': row, 'scope': row.split('-')[0], 'ifr': int(row.split('-IFR')[1]) if '-IFR' in row else 0,
                    'branch': 'none' if not branch else ('IFR%s' % k.group(1) if k else 'span'),
                    'problem': title, 'lane': lane, 'level': level, 'scope_name': name,
                    'card': pi, 'place': place, 'first_in_scope_card': ci == 0, 'f': f, 'plan': plan})
                place += 1
    run['lanes'] = lanes
    by = {s['cid']: s for s in run['solutions']}
    for row in C.read_xlsx(os.path.join(repo, q, q + '_ideas.xlsx'))['아이디어 분류'][1:]:
        if row.get('B') == '채택':
            by[row['E']]['key_rank'] = int(float(row['C']))
    front = {anchor[n] for k in ('solutions', 'patents', 'values') for n in links.get(k, []) if n in anchor}
    for s in run['solutions']:
        s['front'] = s['cid'] in front or 'key_rank' in s
    idx = {}
    with open(os.path.join(repo, q, 'logs', 'late_stage_workers.csv'), encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if r['agent'] == 'Solution Simulator' and r['status'] == 'completed' and r['index']:
                idx[r['solution_id']] = int(r['index'])
    for s in run['solutions']:
        s['merge_index'] = idx.get(re.sub(r'-C\d+$', '', s['cid']))
    run['usage'] = collections.Counter()
    with open(os.path.join(repo, q, 'logs', 'agent_usage.csv'), encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            for key, pre in (('pre', '2. Pre-research'), ('scopes', '3. Research Analysis'), ('rows', '3. Function bot')):
                if r['agent'].startswith(pre):
                    if key == 'pre':
                        run['usage']['pre_eng' if 'Eng' in r['agent'] else 'pre_biz'] += int(r['calls']) + int(r['reused'])
                    run['usage'][key] += int(r['calls']) + int(r['reused'])
    # A problem listed but not solved has no card. Its lane follows from the log when it is the only one and
    # exactly one lane shows one analysis call more than it has cards.
    run['lane_from_log'] = {}
    open_ = [p for p, solved in problems if not solved]
    extra = [v for v in ('eng', 'biz') if run['usage']['pre_' + v] - sum(x == v for x in lanes.values()) == 1]
    if len(open_) == 1 and len(extra) == 1 and run['usage']['pre'] == len(problems):
        run['lane_from_log'][open_[0]] = extra[0]
    return run


def tiers(run):
    """Within a problem card the cards after the key picks fall into few ascending runs of the merge index.
    A new run is read as the next lower review-score tier. Cards pulled up by scope grouping get no tier."""
    rows = []
    for card, group in itertools.groupby(run['solutions'], key=lambda s: s['card']):
        tier, last, drops, n = 1, None, 0, 0
        for s in group:
            if 'key_rank' in s:
                s['tier'] = 0
            elif not s['first_in_scope_card'] or s['merge_index'] is None:
                s['tier'] = None
            else:
                if last is not None:
                    n += 1
                    if s['merge_index'] < last:
                        tier += 1
                        drops += 1
                last, s['tier'] = s['merge_index'], tier
        rows.append({'question': run['q'], 'problem_card': card + 1, 'adjacent_pairs': n, 'descents': drops,
                     'descents_expected_if_random': n / 2, 'tiers': tier})
    return rows


items = collections.defaultdict(list)


def add(type_, kind, q, name, payload, meta=None, na=()):
    mod = C.TYPES[type_][0]
    it = {'id': '%s|%s|%s' % (type_, q, name), 'module': mod, 'type': type_, 'kind': kind, 'q': q, 'payload': payload, 'meta': meta or {}}
    if na:
        it['not_applicable'] = list(na)
    items[mod].append(it)


def size_bin(n):
    return '1-2' if n <= 2 else '3-5' if n <= 5 else '6-10' if n <= 10 else '11+'


ctx = contexts()
questions = sorted(d for d in os.listdir(repo) if re.fullmatch(r'Q-\d{3}', d))
counts, order = [], []
for q in questions:
    run = parse(q)
    sol = run['solutions']
    order += tiers(run)
    # MA-01
    for i, (p, solved) in enumerate(run['problems'], 1):
        add('problem', 'problem', q, 'P%d' % i, {'problem': p}, {'lane': run['lanes'].get(p) or run['lane_from_log'].get(p), 'solved': solved})
    for (i, a), (j, b) in itertools.combinations(enumerate(run['problems'], 1), 2):
        add('problem_pair', 'problem_pair', q, 'P%d-P%d' % (i, j), {'a': a[0], 'b': b[0]})
    add('frame', 'frame', q, 'frame', {'objective': run['objective'], 'problems': [p for p, _ in run['problems']],
                                       'conditions_kept': run['conditions'] or ['(적힌 것 없음)']})
    # MA-02: scope labels
    scopes = {}
    for s in sol:
        scopes.setdefault(s['scope'], s)
    for sid, s in scopes.items():
        add('scope', 'scope_label', q, sid, {'problem': s['problem'], 'scope': s['scope_name']}, {'level': s['level'], 'lane': s['lane']})
    # MA-03: what a solution states about the problem it solves. Only solutions of a single known path.
    rows = collections.defaultdict(list)
    for s in sol:
        if (s['ifr'] == 0 and s['branch'] == 'none') or (s['ifr'] > 0 and s['branch'] == 'IFR%d' % s['ifr']):
            con, ideal = s['f']['Contradiction It Solves, and How'], s['f']['Distance from the Ideal Result']
            if con and ideal:
                s['trace'] = {'contradiction': con[0], 'ideal': ideal[0]}
                rows[s['row']].append(s)
    for r, ss in rows.items():
        s = ss[0]
        add('local_trace', 'additional' if s['ifr'] else 'original', q, r,
            {'problem': s['problem'], 'scope': s['scope_name'], **s['trace']}, {'lane': s['lane'], 'level': s['level']})

    def trace_pair(kind, x, y):
        flip = C.rng('side', q, x['cid'], y['cid']).random() < .5
        a, b = (y, x) if flip else (x, y)
        add('trace_pair', kind, q, '%s~%s' % (x['cid'], y['cid']), {'problem': x['problem'], 'scope': x['scope_name'], 'a': a['trace'], 'b': b['trace']},
            {'lane': x['lane']})
    for r, ss in rows.items():
        if ss[0]['ifr'] and ss[0]['scope'] in rows:
            trace_pair('additional_vs_original', rows[ss[0]['scope']][0], ss[0])
        for x, y in zip(ss[0::2], ss[1::2]):
            trace_pair('same_row_control', x, y)
    # MA-04
    full = lambda s: '%s\n%s' % (s['title'], ' '.join(s['f']['Mechanism'][:1]))

    def pair(kind, name, a, b, meta):
        add('solution_pair', kind, q, name, {'a': a, 'b': b}, meta)
    n_ver = n_cov = 0
    for s in sol:
        vers, cov = s['f'].get('Other Versions to Choose From', []), s['f'].get('Also Covers', [])
        n_ver += len(vers)
        n_cov += len(cov)
        for kind, tag, xs in (('other_version', 'v', vers), ('also_covers', 'c', cov)):
            for i, x in enumerate(xs, 1):
                pair(kind, '%s/%s%d' % (s['cid'], tag, i), full(s), x, {'group_size': size_bin(len(xs)), 'lane': s['lane']})
    vec = C.tfidf_vectors([full(s) for s in sol])
    near, seen = [], set()
    for i in range(len(sol)):
        c, j = max((C.cosine(vec[i], vec[j]), -j) for j in range(len(sol)) if j != i)
        near.append((c, *sorted((i, -j))))
    for c, i, j in near:
        if (i, j) not in seen:
            seen.add((i, j))
            pair('nearest_neighbour', '%s~%s' % (sol[i]['cid'], sol[j]['cid']), full(sol[i]), full(sol[j]),
                 {'cosine': round(c, 4), 'similarity': '<0.3' if c < .3 else '0.3-0.5' if c < .5 else '>=0.5', 'lane': sol[i]['lane']})
    r = C.rng('random-pairs', q)
    far = [(i, j) for i, j in itertools.combinations(range(len(sol)), 2) if (i, j) not in seen]
    for i, j in r.sample(far, min(60 if q == C.EXCEPTION else 3, len(far))):
        pair('random_control', '%s~%s' % (sol[i]['cid'], sol[j]['cid']), full(sol[i]), full(sol[j]), {'lane': sol[i]['lane']})
    # MA-05
    n_case = n_eff = n_generic = 0
    for s in sol:
        base = {'solution': s['title'], 'mechanism': ' '.join(s['f']['Mechanism'][:1]), 'plan': cut(s['plan'], PLAN_CHARS)}
        for i, x in enumerate(s['f'].get('Cases from Other Fields', []), 1):
            n_case += 1
            n_generic += bool(GENERIC.search(x))
            x = GENERIC.sub('', x)
            m = re.match(r'\[(.*?)\]\s*(.*)', x, re.S)
            add('case', 'case', q, '%s/f%d' % (s['cid'], i), {**base, 'case_field': m.group(1) if m else '(적히지 않음)', 'case': m.group(2) if m else x}, {'lane': s['lane']})
        for i, x in enumerate(s['f'].get('Scientific and Business Effects Used', []), 1):
            n_eff += 1
            add('effect', 'effect', q, '%s/e%d' % (s['cid'], i), {**base, 'effect': GENERIC.sub('', x)}, {'lane': s['lane']})
    # MA-06
    size = collections.Counter(s['card'] for s in sol)
    for s in sol:
        add('solution', 'key_pick' if 'key_rank' in s else 'not_picked', q, s['cid'],
            {'solution': s['title'], 'mechanism': ' '.join(s['f']['Mechanism'][:1]), 'plan': cut(s['plan'], PLAN_CHARS)},
            {'key_rank': s.get('key_rank'), 'front': s['front'], 'card': s['card'], 'place': s['place'], 'card_size': size[s['card']], 'tier': s['tier'], 'lane': s['lane'],
             'chars': len(s['title']) + len(' '.join(s['f']['Mechanism'][:1])) + len(cut(s['plan'], PLAN_CHARS))})
    kinds = collections.Counter(it['kind'] for m in items.values() for it in m if it['q'] == q)
    with_id = collections.Counter(s['branch'] if s['branch'] in ('none', 'span') else 'IFR' for s in sol)
    lv = collections.Counter(s['level'] for s in scopes.values())
    counts.append({
        'question': q, 'problems_listed': len(run['problems']), 'problems_eng': sum(v == 'eng' for v in run['lanes'].values()),
        'problems_biz': sum(v == 'biz' for v in run['lanes'].values()), 'problems_not_solved': sum(not ok for _, ok in run['problems']),
        'lane_from_log': len(run['lane_from_log']),
        'problem_pairs': kinds['problem_pair'], 'scopes_analysed_log': run['usage']['scopes'], 'local_rows_log': run['usage']['rows'],
        'scopes_visible': len(scopes), 'scope_SUPER': lv['SUPER'], 'scope_TARGET': lv['TARGET'], 'scope_SUB': lv['SUB'],
        'traces_original': kinds['original'], 'traces_additional': kinds['additional'], 'trace_pairs': kinds['additional_vs_original'],
        'trace_pairs_control': kinds['same_row_control'], 'raw_ideas': run['raw_ideas'], 'final_solutions': len(sol),
        'solutions_with_versions': sum(bool(s['f'].get('Other Versions to Choose From')) for s in sol), 'other_versions': n_ver,
        'also_covers': n_cov, 'neighbour_pairs': kinds['nearest_neighbour'], 'solutions_with_cases': sum(bool(s['f'].get('Cases from Other Fields')) for s in sol),
        'cases': n_case, 'cases_marked_general_knowledge': n_generic, 'solutions_with_effects': sum(bool(s['f'].get('Scientific and Business Effects Used')) for s in sol),
        'effects': n_eff, 'key_picks': sum('key_rank' in s for s in sol), 'front_page': sum(s['front'] for s in sol),
        'branch_original_only': with_id['none'], 'branch_one_additional': with_id['IFR'], 'branch_several': with_id['span'],
        'tier_known': sum(s['tier'] is not None for s in sol)})

for label, sel in (('regular 20', [c for c in counts if c['question'] != C.EXCEPTION]), ('all 21', list(counts))):
    counts.append({'question': label, **{k: sum(c[k] or 0 for c in sel) for k in sel[0] if k != 'question'}})
for mod, its in sorted(items.items()):
    assert len({x['id'] for x in its}) == len(its), 'duplicate ids in ' + mod
    C.write_jsonl(os.path.join(out, 'items', mod + '.jsonl'), its)
C.write_json(os.path.join(out, 'contexts.json'), {q: ctx[q] for q in questions})
C.write_csv(os.path.join(out, 'tables', 'inventory_counts.csv'), counts)
C.write_csv(os.path.join(out, 'tables', 'order_check.csv'), order)
for c in counts[-2:]:
    print(c)
for g, sel in (('regular 20', [o for o in order if o['question'] != C.EXCEPTION]), (C.EXCEPTION, [o for o in order if o['question'] == C.EXCEPTION])):
    print(g, 'order check: adjacent pairs', sum(o['adjacent_pairs'] for o in sel), 'descents', sum(o['descents'] for o in sel))
