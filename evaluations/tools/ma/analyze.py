"""Tables and report from merged verdicts.
usage: python -I analyze.py <sample.jsonl> <merged.jsonl> <reliability.csv> <out dir> [--synthetic]
Writes precision.csv, per_question.csv, breakdown.csv, contrasts.csv, lane_confusion.csv, ranking_per_question.csv, ranking_summary.csv, matrices.csv, REPORT.md and tables/*.tex
"""
import collections
import csv
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C
import latex_tables as L

args = [a for a in sys.argv[1:] if a != '--synthetic']
synthetic = '--synthetic' in sys.argv
sample, out = C.read_jsonl(args[0]), args[3]
settled = {x['id']: x['settled'] for x in sample if x.get('settled')}  # decided by the records: a parent or a resource that does not exist is wrong
verdict = {**settled, **{r['id']: {**r['verdict'], **settled.get(r['id'], {})} for r in C.read_jsonl(args[1])}}
with open(args[2], encoding='utf-8-sig') as f:
    rel = list(csv.DictReader(f))
low = {(r['group'], r['type'], r['criterion']) for r in rel if r['low_agreement']}
flag = lambda group, type_, crit: 'yes' if any((group, type_, c) in low for c in crit) else ''


def uses(f, *crit):
    """Remember which criteria an outcome rests on, for the agreement flag."""
    f.crit = set(crit)
    return f


def yes(c, least=1):
    return uses(lambda v, it: None if v.get(c) is None else int(v[c] >= least), c)


def less(c, limit):
    return uses(lambda v, it: None if v.get(c) is None else int(v[c] < limit), c)


def where_asked(c):
    """A criterion that does not apply to some items does not count against them."""
    return uses(lambda v, it: 1 if c in it.get('not_applicable', []) else yes(c)(v, it), c)


def every(*tests):
    def f(v, it):
        xs = [t(v, it) for t in tests]
        return 0 if 0 in xs else None if None in xs else 1
    return uses(f, *set().union(*(t.crit for t in tests)))


def lane(accept_both):
    def f(v, it):
        if not it['meta'].get('lane') or v.get('lane') is None:
            return None
        return int(v['lane'] == it['meta']['lane'] or (accept_both and v['lane'] == 'both'))
    return uses(f, 'lane')


def level(accept_unclear):
    return uses(lambda v, it: None if v.get('level') is None else int(v['level'] == it['meta']['level'] or (accept_unclear and v['level'] == 'unclear')), 'level')


useful = every(yes('G'), yes('C'), yes('M', 2))
# type -> [(outcome name, what counts as 1)]
OUTCOMES = {
    'problem': [('faithful', yes('faithful')), ('lane = judge', lane(False)), ('lane = judge or both', lane(True))],
    'problem_pair': [('distinct', yes('distinct'))],
    'frame': [('goal kept', yes('goal_kept')), ('fixed conditions kept', yes('fixed_kept')), ('nothing added', yes('no_added')), ('all harms covered', yes('coverage', 2))],
    'scope': [('coherent and relevant', every(yes('region'), yes('relevant'))), ('coherent region', yes('region')), ('relevant', yes('relevant')), ('level = judge', level(False)), ('level = judge or unclear', level(True))],
    'resource': [('exists (certain)', yes('exists', 2)), ('exists (certain or conditional)', yes('exists')), ('parent right', yes('parent_ok')), ('relevant', yes('relevant')),
                 ('all right', every(yes('exists'), where_asked('parent_ok'), yes('relevant')))],
    'scope_record': [('coherent and relevant', every(yes('region'), yes('relevant'))), ('coherent region', yes('region')), ('relevant', yes('relevant')), ('level = judge', level(False)), ('level = judge or unclear', level(True))],
    'scope_link': [('resource belongs to scope', yes('belongs'))],
    'local_trace': [('grounded', yes('grounded')), ('ideal fits problem', yes('ideal_ok')), ('both', every(yes('grounded'), yes('ideal_ok')))],
    'trace_pair': [('distinct', yes('distinct'))],
    'local_record': [('grounded', yes('grounded')), ('not a paraphrase', yes('not_paraphrase')), ('ideal fits problem', yes('ideal_ok')),
                     ('all right', every(yes('grounded'), where_asked('not_paraphrase'), yes('ideal_ok')))],
    'solution_pair': [('same solution', yes('same', 2)), ('same or overlapping', yes('same')), ('different', less('same', 1)), ('different or overlapping', less('same', 2))],
    'case': [('relevant and transfer sound', every(yes('relevant'), yes('transfer_ok'))), ('relevant', yes('relevant')), ('transfer sound', yes('transfer_ok')), ('really another field', yes('cross_field')),
             ('all three', every(yes('relevant'), yes('transfer_ok'), yes('cross_field')))],
    'effect': [('relevant and used consistently', every(yes('relevant'), yes('consistent'))), ('a general effect, not a design step', yes('is_effect')), ('relevant', yes('relevant')), ('used consistently', yes('consistent')), ('principle stated correctly', yes('principle_ok')),
               ('all three', every(yes('relevant'), yes('consistent'), yes('principle_ok')))],
    'solution': [('useful (G1 C1 M2)', useful), ('goal', yes('G')), ('conditions', yes('C')), ('mechanism sound', yes('M', 2))],
}
BREAK = ['solved', 'depth', 'basis', 'level', 'lane', 'group_size', 'similarity', 'original_target', 'whole_names']
pct = lambda x: '' if x is None else round(100 * x, 1)


def estimate(rows, label):
    """rows: [(question, 0/1, frame size of the question)]"""
    k, n = sum(r[1] for r in rows), len(rows)
    lo, hi = C.wilson(k, n)
    by = collections.defaultdict(list)
    for q, x, fq in rows:
        by[q].append((x, fq))
    cells = [(sum(x for x, _ in v), len(v), v[0][1]) for _, v in sorted(by.items())]
    pooled = lambda g: sum(a for a, _, _ in g) / sum(b for _, b, _ in g)
    weighted = lambda g: sum(f * a / b for a, b, f in g) / sum(f for _, _, f in g)
    b1, b2 = C.bootstrap(cells, pooled, label)
    return {'n': n, 'yes': k, 'precision_pct': pct(k / n), 'wilson_low': pct(lo), 'wilson_high': pct(hi), 'questions': len(cells),
            'boot_low': pct(b1), 'boot_high': pct(b2), 'weighted_pct': pct(weighted(cells)),
            'question_mean_pct': pct(sum(a / b for a, b, _ in cells) / len(cells))}


precision, per_q, breakdown = [], [], []
groups = collections.defaultdict(list)
for it in sample:
    groups[(it['module'], it['group'], it['type'], it['kind'])].append(it)
for (mod, group, type_, kind), its in sorted(groups.items()):
    for name, f in OUTCOMES[type_]:
        head = {'module': mod, 'group': group, 'kind': kind, 'outcome': name}
        head_flag = flag(group, type_, f.crit)
        scored = [(it, f(verdict.get(it['id'], {}), it)) for it in its]
        rows = [(it['q'], x, it['frame_q']) for it, x in scored if x is not None]
        if not rows:
            continue
        precision.append({**head, **estimate(rows, '/'.join((group, kind, name))), 'no_result': len(its) - len(rows), 'low_agreement': head_flag})
        for q in sorted({r[0] for r in rows}):
            xs = [r[1] for r in rows if r[0] == q]
            lo, hi = C.wilson(sum(xs), len(xs))
            per_q.append({**head, 'question': q, 'n': len(xs), 'yes': sum(xs), 'precision_pct': pct(sum(xs) / len(xs)), 'wilson_low': pct(lo), 'wilson_high': pct(hi), 'low_agreement': head_flag})
        for key in BREAK:
            vals = collections.defaultdict(list)
            for it, x in scored:
                if x is not None and it['meta'].get(key) is not None:
                    vals[str(it['meta'][key])].append((it['q'], x, it['frame_q']))
            if len(vals) > 1:
                for v, rs in sorted(vals.items()):
                    e = estimate(rs, '/'.join((group, kind, name, key, v)))
                    breakdown.append({**head, 'by': key, 'value': v, **{k: e[k] for k in ('n', 'yes', 'precision_pct', 'wilson_low', 'wilson_high', 'questions', 'boot_low', 'boot_high')}, 'low_agreement': head_flag})

# ---------- contrasts between two kinds, questions drawn together ----------
contrasts = []
for name, outcome, one, two in (('MA-03 additional vs original pairs minus same-row control', 'distinct', 'additional_vs_original', 'same_row_control'),
                                ('MA-03 grounded: additional minus original', 'grounded', 'additional', 'original'),
                                ('MA-04 same solution: other version minus nearest neighbour', 'same solution', 'other_version', 'nearest_neighbour'),
                                ('MA-04 same solution: nearest neighbour minus random pair', 'same solution', 'nearest_neighbour', 'random_control')):
    cell = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in per_q:
        if r['group'] == 'regular' and r['outcome'] == outcome and r['kind'] in (one, two):
            i = 0 if r['kind'] == one else 2
            cell[r['question']][i] += r['yes']
            cell[r['question']][i + 1] += r['n']

    def gap(g):
        a, n, b, m = (sum(c[i] for c in g) for i in range(4))
        return a / n - b / m if n and m else None
    g = [cell[q] for q in sorted(cell)]
    if g and gap(g) is not None:
        lo, hi = C.bootstrap(g, gap, name)
        both = [c for c in g if c[1] and c[3]]
        each = lambda g: sum(c[0] / c[1] - c[2] / c[3] for c in g) / len(g)
        lo2, hi2 = C.bootstrap(both, each, name + '/per question')
        only = lambda i, j: ' '.join(q for q in sorted(cell) if cell[q][i] and not cell[q][j])
        contrasts.append({'contrast': name, 'n_first': sum(c[1] for c in g), 'n_second': sum(c[3] for c in g), 'difference_pp': pct(gap(g)),
                          'boot_low': pct(lo), 'boot_high': pct(hi), 'questions': len(g),
                          'mean_of_question_differences_pp': pct(each(both)), 'mean_boot_low': pct(lo2), 'mean_boot_high': pct(hi2), 'questions_in_both': len(both),
                          'n_first_in_both': sum(c[1] for c in both), 'n_second_in_both': sum(c[3] for c in both), 'only_in_first': only(1, 3), 'only_in_second': only(3, 1),
                          'low_agreement': 'yes' if any(p['low_agreement'] for p in precision if p['group'] == 'regular' and p['outcome'] == outcome and p['kind'] in (one, two)) else ''})

confusion = collections.Counter((it['group'], it['meta']['lane'], verdict.get(it['id'], {}).get('lane')) for it in sample if it['type'] == 'problem' and it['meta'].get('lane'))
confusion = [{'group': g, 'system_lane': a, 'judge_lane': b or 'no result', 'n': n, 'low_agreement': flag(g, 'problem', ['lane'])} for (g, a, b), n in sorted(confusion.items(), key=str)]


# ---------- MA-06: does the system's order put useful solutions first ----------
# All key picks are judged, the others are a sample: every judged solution stands for w = frame / sample solutions of its question.
def pairs(rows, value, drawn=None):
    """drawn = (N, n): two not-picked solutions of one question were drawn together without replacement, so their pair stands for N(N-1)/[n(n-1)] pairs, not (N/n)^2.
    Weight of concordant, discordant and tied pairs (useful, not useful) inside each problem card, and their number. A lower value is shown earlier."""
    con = dis = tie = n = 0
    cards = collections.defaultdict(list)
    for m, u, w in rows:
        if value(m) is not None:
            cards[m['card']].append((value(m), u, w, not m['key_rank']))
    fix = 1 if not drawn else drawn[0] * (drawn[0] - 1) / (drawn[1] * (drawn[1] - 1)) / (drawn[0] / drawn[1]) ** 2
    for xs in cards.values():
        for a, ua, wa, sa in xs:
            for b, ub, wb, sb in xs:
                if ua and not ub:
                    n += 1
                    w = wa * wb * (fix if sa and sb else 1)
                    con += w * (a < b)
                    dis += w * (a > b)
                    tie += w * (a == b)
    return con, dis, tie, n


def auc(g):
    n = sum(sum(x[:3]) for x in g)
    return None if not n else sum(x[0] + x[2] / 2 for x in g) / n


def spearman(rows, grades):
    """Weighted rank correlation between being shown early (place inside the card, scaled 0-1) and the graded verdict."""
    early = [1 - (m['place'] / (m['card_size'] - 1) if m['card_size'] > 1 else .5) for m, _, _ in rows]
    ws = [w for _, _, w in rows]
    rank = lambda xs: [sum(w * ((y < x) + (y == x) / 2) for y, w in zip(xs, ws)) for x in xs]
    a, b, W = rank(early), rank(grades), sum(ws)
    ma, mb = (sum(w * x for w, x in zip(ws, v)) / W for v in (a, b))
    va, vb = (sum(w * (x - m) ** 2 for w, x in zip(ws, v)) for v, m in ((a, ma), (b, mb)))
    return None if not va or not vb else sum(w * (x - ma) * (y - mb) for w, x, y in zip(ws, a, b)) / (va * vb) ** .5


rank_q, cells = [], []
drawn = {it['q']: (it['frame_q'], it['sample_q']) for it in sample if it['kind'] == 'not_picked'}
by_q = collections.defaultdict(list)
for it in sample:
    if it['type'] == 'solution' and it['group'] == 'regular':
        v = verdict.get(it['id'], {})
        u = useful(v, it)
        if u is not None:
            # a zero in G or C decides 'not useful' even when M is unreadable
            by_q[it['q']].append((it['meta'], u, it['frame_q'] / it['sample_q'], v['G'] * v['C'] * v['M'] if None not in (v['G'], v['C'], v['M']) else 0))
share3 = lambda rows: (sum(u * w for _, u, w in rows), sum(w for _, _, w in rows), len(rows))
for q, rows in sorted(by_q.items()):
    mu = [r[:3] for r in rows]
    later = [r for r in mu if not r[0]['key_rank']]
    c = {'q': q, 'all': share3(mu), 'key': share3([r for r in mu if r[0]['key_rank']]), 'top1': share3([r for r in mu if r[0]['key_rank'] == 1]), 'rest': share3(later),
         'front': share3([r for r in mu if r[0]['front']]), 'off': share3([r for r in mu if not r[0]['front']]),
         'auc_all': pairs(mu, lambda m: m['place']), 'auc_later': pairs(later, lambda m: m['place']), 'auc_tier': pairs(later, lambda m: m['tier']),
         'rho': spearman(mu, [g for _, _, _, g in rows])}
    c.update({k + '_pair': pairs(r, v, drawn.get(q)) for k, r, v in (('auc_all', mu, lambda m: m['place']), ('auc_later', later, lambda m: m['place']), ('auc_tier', later, lambda m: m['tier']))})
    cells.append(c)
    share = lambda k: pct(c[k][0] / c[k][1]) if c[k][1] else ''
    three = lambda x: None if x is None else round(x, 3)
    rank_q.append({'question': q, 'judged': len(mu), 'useful_pct_weighted': share('all'), 'precision_at_1_pct': share('top1'), 'key_picks': c['key'][2], 'precision_at_k_pct': share('key'),
                   'not_picked_judged': c['rest'][2], 'not_picked_pct': share('rest'), 'front_page_judged': c['front'][2], 'front_page_pct_weighted': share('front'),
                   'not_front_page_pct_weighted': share('off'), 'auc_display_order': three(auc([c['auc_all']])), 'auc_without_key_picks': three(auc([c['auc_later']])),
                   'auc_inferred_tier': three(auc([c['auc_tier']])), 'spearman': three(c['rho'])})


def ratio(name):
    return lambda g: (lambda a, b: a / b if b else None)(sum(c[name][0] for c in g), sum(c[name][1] for c in g))


def diff(a, b):
    def f(g):
        x, y = ratio(a)(g), ratio(b)(g)
        return None if x is None or y is None else x - y
    return f


def chance(g):
    """Precision at k of a random pick of the same number per question."""
    n = sum(c['key'][1] for c in g)
    return sum(c['key'][1] * c['all'][0] / c['all'][1] for c in g) / n if n else None


def mean_rho(g):
    xs = [c['rho'] for c in g if c['rho'] is not None]
    return sum(xs) / len(xs) if xs else None


summary = []
if cells:
    def line(name, f, n, unit, wil=None):
        v, (lo, hi) = f(cells), C.bootstrap(cells, f, name)
        fmt = (lambda x: None if x is None else round(100 * x, 1)) if unit == '%' else (lambda x: None if x is None else round(x, 3))
        w = C.wilson(*wil) if wil else (None, None)
        summary.append({'measure': name, 'n': n, 'unit': unit, 'value': fmt(v), 'wilson_low': fmt(w[0]), 'wilson_high': fmt(w[1]), 'boot_low': fmt(lo), 'boot_high': fmt(hi), 'questions': len(cells),
                        'low_agreement': flag('regular', 'solution', ('G', 'C', 'M'))})
    num = lambda k: sum(c[k][2] for c in cells)
    full = lambda k: (sum(c[k][0] for c in cells), num(k))   # only where every item is judged (weight 1)
    npairs = lambda k: sum(c[k][3] for c in cells)
    line('useful share, all final solutions (weighted)', ratio('all'), num('all'), '%')
    line('precision at 1 (first key pick)', ratio('top1'), num('top1'), '%', full('top1'))
    line('precision at k (all key picks)', ratio('key'), num('key'), '%', full('key'))
    line('same number picked at random', chance, num('key'), '%')
    line('not picked (weighted)', ratio('rest'), num('rest'), '%')
    line('picked minus not picked', diff('key', 'rest'), num('all'), '%')
    line('front page (key, patent, high value; weighted)', ratio('front'), num('front'), '%')
    line('front page minus the rest', diff('front', 'off'), num('all'), '%')
    line('AUC of display order inside a problem', lambda g: auc([c['auc_all'] for c in g]), npairs('auc_all'), 'pairs')
    line('AUC without the key picks', lambda g: auc([c['auc_later'] for c in g]), npairs('auc_later'), 'pairs')
    line('AUC of inferred review tier', lambda g: auc([c['auc_tier'] for c in g]), npairs('auc_tier'), 'pairs')
    for k, name in (('auc_all', 'AUC of display order inside a problem'), ('auc_later', 'AUC without the key picks'), ('auc_tier', 'AUC of inferred review tier')):
        line(name + ', pair weight N(N-1)/[n(n-1)]', lambda g, k=k: auc([c[k + '_pair'] for c in g]), npairs(k), 'pairs')
    line('mean Spearman, early place and graded verdict (weighted)', mean_rho, sum(c['rho'] is not None for c in cells), 'questions')

P = lambda f: os.path.join(out, f)
C.write_csv(P('precision.csv'), precision)
C.write_csv(P('per_question.csv'), per_q)
C.write_csv(P('breakdown.csv'), breakdown)
C.write_csv(P('contrasts.csv'), contrasts)
C.write_csv(P('lane_confusion.csv'), confusion, ['group', 'system_lane', 'judge_lane', 'n', 'low_agreement'])
C.write_csv(P('ranking_per_question.csv'), rank_q)
C.write_csv(P('ranking_summary.csv'), summary)
counts = L.matrices(P('tables'), sample, verdict, low)
L.rates(P('tables'), precision)
C.write_csv(P('matrices.csv'), counts)


def md(rows, cols):
    show = lambda x: '' if x is None else str(x)
    return '\n'.join(['| ' + ' | '.join(h for _, h in cols) + ' |', '|' + ' --- |' * len(cols)] + ['| ' + ' | '.join(show(r.get(c)) for c, _ in cols) + ' |' for r in rows])


NAMES = {'MA-01': '문제 재정의', 'MA-02': '자원과 범위', 'MA-03': '추가 국소 문제', 'MA-04': '병합', 'MA-04b': '병합(형식을 가린 확인 심사)', 'MA-05': '다른 분야 사례와 효과', 'MA-06': '상위 해법 선별'}
GROUP = {'regular': '정규 20문항', 'exception': 'Q-018(본문에서 따라가는 예, 따로 냄)', 'stage': 'MCP 경로의 표준 깊이 실행(조건 A), 따로 냄'}
MAIN = [('kind', '항목'), ('outcome', '판정'), ('n', 'n'), ('yes', '그렇다'), ('precision_pct', '비율 %'), ('wilson_low', 'Wilson 하한'), ('wilson_high', 'Wilson 상한'),
        ('questions', '문항 수'), ('boot_low', '문항 부트스트랩 하한'), ('boot_high', '문항 부트스트랩 상한'), ('weighted_pct', '모집단 가중 %'), ('no_result', '대상 아님·판정 없음'), ('low_agreement', '낮은 일치')]
LOW = [('low_agreement', '낮은 일치')]
text = ['# 모듈별 정확도 결과' + (' (합성 판정, 실제 결과 아님)' if synthetic else ''), '']
if synthetic:
    text += ['**이 보고서의 판정은 난수로 만든 것이다. 수치를 인용하지 않는다.**', '']
text += ['비율은 심사 세 회의 다수결을 표본 전체로 모은 값이다. Wilson 구간은 항목이 서로 독립이라고 본 95% 구간이고, 부트스트랩 구간은 문항을 다시 뽑은 95% 구간(10,000회)이다. '
         '한 문항 안의 항목은 서로 닮으므로 논문에는 문항 부트스트랩 구간을 앞세운다. 모집단 가중은 문항마다 표본이 나온 전체 항목 수로 가중한 값이다. "낮은 일치"는 그 값이 기대는 기준 가운데 Fleiss의 카파가 0.6보다 낮은 것이 있다는 표시다.', '']
for mod in sorted({p['module'] for p in precision}):
    text += ['## %s %s' % (mod, NAMES[mod]), '']
    for g in ('regular', 'exception', 'stage'):
        rows = [p for p in precision if p['module'] == mod and p['group'] == g]
        if rows:
            text += ['### ' + GROUP[g], '', md(rows, MAIN), '']
    rows = [b for b in breakdown if b['module'] == mod]
    if rows:
        text += ['### 나누어 본 값', '', md(rows, [('group', '묶음')] + MAIN[:2] + [('by', '기준'), ('value', '값')] + MAIN[2:10] + LOW), '']
    rows = [c for c in contrasts if c['contrast'].startswith(mod[:5])]
    if rows:
        text += ['### 두 묶음의 차이(정규 20문항)', '', md(rows, [('contrast', '비교'), ('difference_pp', '차이(퍼센트포인트)'), ('boot_low', '문항 부트스트랩 하한'), ('boot_high', '문항 부트스트랩 상한'), ('n_first', 'n(앞)'), ('n_second', 'n(뒤)'), ('questions', '문항 수'), ('mean_of_question_differences_pp', '문항별 차이의 평균'), ('mean_boot_low', '하한'), ('mean_boot_high', '상한'), ('questions_in_both', '두 묶음에 다 있는 문항'), ('only_in_first', '앞에만 있는 문항'), ('only_in_second', '뒤에만 있는 문항')] + LOW), '']
    if mod == 'MA-01':
        text += ['### 경로 분류의 대조표', '', md(confusion, [('group', '묶음'), ('system_lane', '시스템'), ('judge_lane', '심사자'), ('n', 'n')] + LOW), '']
    if mod == 'MA-06' and summary:
        text += ['### 순서와 유용성', '', md(summary, [('measure', '지표'), ('value', '값'), ('unit', '단위'), ('n', 'n'), ('wilson_low', 'Wilson 하한'), ('wilson_high', 'Wilson 상한'),
                                                    ('boot_low', '문항 부트스트랩 하한'), ('boot_high', '문항 부트스트랩 상한'), ('questions', '문항 수')] + LOW), '',
                 '채택하지 않은 해법은 표본만 판정했다. 모두를 아우르는 값은 표본 하나가 대신하는 해법 수로 가중했다. '
                 '검토 점수는 저장된 기록에 없다. 순서는 리포트에 놓인 자리이고, 등급은 그 자리에서 추정한 것이다.', '',
                 md(rank_q, [(k, k) for k in rank_q[0]]), '']
text += ['## 심사의 일치도', '', md(rel, [(k, k) for k in rel[0]]), '', '한 값이 대부분인 기준에서는 일치율이 높아도 카파가 낮게 나온다. 둘을 함께 읽는다.', '']
with open(P('REPORT.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(text))
print('precision rows', len(precision), 'breakdown rows', len(breakdown), 'ranked questions', len(rank_q))
