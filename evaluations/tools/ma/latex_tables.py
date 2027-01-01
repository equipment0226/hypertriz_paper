r"""Confusion matrices and rate tables as LaTeX math blocks (array). They compile inside any display-math environment
(amsmath for \text, a Korean package for the labels) and KaTeX renders them. One file per table, no delimiters inside.
usage: python -I latex_tables.py <out dir>      writes the layout only, with a placeholder in every cell
analyze.py imports this file and writes the filled tables.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

WAIT = r'\text{측정 진행 중}'
GROUPS = {'regular': '정규 20문항', 'exception': 'Q-018'}  # laid out before judging; 'stage' tables are written when stage items are there
STAGE = 'stage'
NONE = '결과 없음'
is_kind = lambda *k: lambda it, v: it['kind'] in k
judge = lambda c, x: lambda it, v: v.get(c) == x
meta = lambda k, x: lambda it, v: it['meta'].get(k) == x
LANES = [('공학', 'eng'), ('경영', 'biz')]
LEVELS = [('상위 체계', 'SUPER'), ('대상', 'TARGET'), ('하위 체계', 'SUB')]


def useful(v):
    got = [v.get('G'), v.get('C'), v.get('M')]
    if 0 in got[:2] or got[2] in (0, 1):
        return 0
    return None if None in got else 1


def scale(c, *cols):
    """Columns of one judged criterion: [(label, value)]."""
    return [(label, judge(c, x)) for label, x in cols]


# file, item type, caption, name of the rows, rows, columns, criteria used, groups
MATRICES = [
    ('ma01_lane', 'problem', '경로 분류: 시스템과 심사자', '시스템의 경로', [(a, meta('lane', b)) for a, b in LANES],
     scale('lane', ('심사자: 공학', 'eng'), ('심사자: 경영', 'biz'), ('심사자: 둘 다', 'both')), ['lane']),
    ('ma01_faithful', 'problem', '나눈 문제의 충실성', '시스템의 경로', [(a, meta('lane', b)) for a, b in LANES], scale('faithful', ('원문에 충실', 1), ('충실하지 않음', 0)), ['faithful']),
    ('ma01_pairs', 'problem_pair', '나눈 문제끼리 서로 다른가', '시스템의 결정', [('따로 둔 문제 쌍', is_kind('problem_pair'))], scale('distinct', ('서로 다름', 1), ('같은 문제', 0)), ['distinct']),
    ('ma02_level', 'scope', '범위의 층위: 시스템과 심사자', '시스템의 층위', [(a, meta('level', b)) for a, b in LEVELS],
     scale('level', *[('심사자: ' + a, b) for a, b in LEVELS], ('심사자: 가를 수 없음', 'unclear')), ['level']),
    ('ma02_scope', 'scope', '범위의 타당성', '한 덩어리로 짚히는가', [('그렇다', judge('region', 1)), ('아니다', judge('region', 0)), (NONE, judge('region', None))],
     scale('relevant', ('문제와 이어짐', 1), ('이어지지 않음', 0)), ['region', 'relevant']),
    ('ma03_pairs', 'trace_pair', '추가 국소 문제가 원래 문제와 다른가(대리 측정)', '짝의 종류', [('추가 문제와 원래 문제', is_kind('additional_vs_original')), ('같은 국소 문제(대조)', is_kind('same_row_control'))],
     scale('distinct', ('서로 다름', 1), ('같은 문제', 0)), ['distinct']),
    ('ma03_grounded', 'local_trace', '국소 문제의 근거(대리 측정)', '국소 문제', [('원래 문제', is_kind('original')), ('추가 문제', is_kind('additional'))], scale('grounded', ('근거 있음', 1), ('근거 없음', 0)), ['grounded']),
    ('ma03_ideal', 'local_trace', '이상 상태가 국소 문제와 맞는가(대리 측정)', '국소 문제', [('원래 문제', is_kind('original')), ('추가 문제', is_kind('additional'))], scale('ideal_ok', ('맞음', 1), ('맞지 않음', 0)), ['ideal_ok']),
    ('ma04_merge', 'solution_pair', '병합: 시스템의 결정과 심사자의 판정', '시스템의 결정',
     [('다른 버전으로 합침', is_kind('other_version')), ('따로 둔 가까운 이웃', is_kind('nearest_neighbour')), ('무작위 대조 쌍', is_kind('random_control'))],
     scale('same', ('같은 해법', 2), ('겹침', 1), ('다른 해법', 0)), ['same']),
    ('ma04_also_covers', 'solution_pair', '병합: 함께 담은 것과 대표', '시스템의 결정', [('함께 담은 것', is_kind('also_covers'))], scale('same', ('같은 해법', 2), ('겹침', 1), ('다른 해법', 0)), ['same']),
    ('ma05_case', 'case', '다른 분야 사례', '해법과 관련 있는가', [('그렇다', judge('relevant', 1)), ('아니다', judge('relevant', 0)), (NONE, judge('relevant', None))],
     scale('transfer_ok', ('옮겨 쓰기 타당', 1), ('타당하지 않음', 0)), ['relevant', 'transfer_ok']),
    ('ma05_effect', 'effect', '과학 효과', '해법과 관련 있는가', [('그렇다', judge('relevant', 1)), ('아니다', judge('relevant', 0)), (NONE, judge('relevant', None))],
     scale('consistent', ('원리와 맞게 쓰임', 1), ('맞지 않게 쓰임', 0)), ['relevant', 'consistent']),
    ('ma06_selection', 'solution', '상위 해법 선별', '시스템의 결정', [('채택', is_kind('key_pick')), ('채택하지 않음(표본)', is_kind('not_picked'))],
     [('유용함', lambda it, v: useful(v) == 1), ('유용하지 않음', lambda it, v: useful(v) == 0)], ['G', 'C', 'M']),
]
# the stratum of stage records (condition-A runs)
STAGE_MATRICES = [
    ('ma02_level', 'scope_record', '범위의 층위: 시스템과 심사자', '시스템의 층위', [(a, meta('level', b)) for a, b in LEVELS],
     scale('level', *[('심사자: ' + a, b) for a, b in LEVELS], ('심사자: 가를 수 없음', 'unclear')), ['level']),
    ('ma02_resource', 'resource', '자원이 실제로 있는가', '자원의 깊이', [('깊이 %d' % d, is_kind('depth_%d' % d)) for d in C.T], scale('exists', ('있음', 2), ('조건에 따라 있음', 1), ('없음', 0)), ['exists']),
    ('ma02_parent', 'resource', '부모 연결(뿌리 자원은 해당 없음)', '자원의 깊이', [('깊이 %d' % d, is_kind('depth_%d' % d)) for d in C.T], scale('parent_ok', ('맞음', 1), ('틀림', 0)), ['parent_ok']),
    ('ma02_link', 'scope_link', '범위가 든 자원', '연결', [('범위와 자원', is_kind('scope_link'))], scale('belongs', ('맞음', 1), ('틀림', 0)), ['belongs']),
    ('ma03_grounded', 'local_record', '국소 문제의 근거', '국소 문제', [('원래 문제', is_kind('original')), ('추가 문제', is_kind('additional'))], scale('grounded', ('근거 있음', 1), ('근거 없음', 0)), ['grounded']),
    ('ma03_ideal', 'local_record', '이상 상태가 국소 문제와 맞는가', '국소 문제', [('원래 문제', is_kind('original')), ('추가 문제', is_kind('additional'))], scale('ideal_ok', ('맞음', 1), ('맞지 않음', 0)), ['ideal_ok']),
]
# module -> [(kind, outcome name in analyze.py, label)]
RATES = {
    'MA-01': [('problem', 'faithful', '문제가 원문에 충실'), ('problem_pair', 'distinct', '문제 쌍이 서로 다름'), ('problem', 'lane = judge', '경로가 심사자와 같음'),
              ('problem', 'lane = judge or both', '경로가 같거나 심사자가 둘 다로 봄')],
    'MA-02': [('scope_label', 'coherent and relevant', '범위가 한 덩어리이고 문제와 이어짐'), ('scope_label', 'level = judge', '층위가 심사자와 같음')],
    'MA-03': [('additional_vs_original', 'distinct', '추가 문제와 원래 문제가 서로 다름'), ('same_row_control', 'distinct', '대조 짝이 서로 다름'),
              ('additional', 'grounded', '추가 문제에 근거가 있음'), ('original', 'grounded', '원래 문제에 근거가 있음')],
    'MA-04': [('other_version', 'different', '과병합: 합친 안이 다른 해법'), ('other_version', 'different or overlapping', '과병합, 겹침도 다름으로 셈'),
              ('nearest_neighbour', 'same solution', '남은 중복: 따로 둔 이웃이 같은 해법'), ('nearest_neighbour', 'same or overlapping', '남은 중복, 겹침도 같음으로 셈'),
              ('random_control', 'same solution', '무작위 대조 쌍이 같은 해법'), ('random_control', 'same or overlapping', '무작위 대조 쌍, 겹침도 같음으로 셈')],
    'MA-05': [('case', 'relevant and transfer sound', '사례가 관련 있고 옮겨 쓰기 타당'), ('case', 'really another field', '사례가 정말 다른 분야'),
              ('effect', 'relevant and used consistently', '효과가 관련 있고 원리와 맞게 쓰임'), ('effect', 'principle stated correctly', '효과의 원리가 맞게 적힘')],
    'MA-06': [('key_pick', 'useful (G1 C1 M2)', '채택한 해법이 유용함'), ('not_picked', 'useful (G1 C1 M2)', '채택하지 않은 해법이 유용함')],
}

RATES['MA-04b'] = RATES['MA-04']
STAGE_RATES = {
    'MA-02': [('depth_%d' % d, o, '깊이 %d: %s' % (d, t)) for d in C.T for o, t in (('exists (certain or conditional)', '자원이 있음'), ('parent right', '부모가 맞음'), ('relevant', '문제와 이어짐')) if d or o != 'parent right'] +
             [('scope_link', 'resource belongs to scope', '범위가 든 자원이 맞음'), ('scope_record', 'coherent and relevant', '범위가 한 덩어리이고 문제와 이어짐'), ('scope_record', 'level = judge', '층위가 심사자와 같음')],
    'MA-03': [('additional', 'grounded', '추가 문제에 근거가 있음'), ('original', 'grounded', '원래 문제에 근거가 있음'), ('additional', 'not a paraphrase', '추가 문제가 원래 문제와 다름'), ('additional', 'ideal fits problem', '추가 문제의 이상 상태가 맞음')],
}


def groups_of(name):
    return ['regular'] if name.startswith('ma06') else list(GROUPS)


def array(spec, head, rows):
    return '\n'.join([r'\begin{array}{%s}' % spec, r'\hline', ' & '.join(head) + r' \\', r'\hline'] + [' & '.join(r) + r' \\' for r in rows] + [r'\hline', r'\end{array}']) + '\n'


text = lambda s: r'\text{%s}' % s.replace('%', r'\%')


def write(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(body)


def matrices(out, items=None, verdict=None, low=()):
    """items None: layout only. low: {(group, type, criterion)} with low agreement; such tables carry a dagger on the row heading."""
    counts = []
    have = None if items is None else {(it['group'], it['type']) for it in items}  # tables only for what was sampled
    for stage, (name, type_, caption, rowname, rows, cols, crit) in [(0, m) for m in MATRICES] + [(1, m) for m in STAGE_MATRICES]:
        for g in [STAGE] if stage else groups_of(name):
            if (items is None and stage) or (have is not None and (g, type_) not in have):
                continue
            mark = r'^{\dagger}' if any((g, type_, c) in low for c in crit) else ''
            own = [(it, verdict.get(it['id'], {})) for it in items if it['group'] == g and it['type'] == type_] if items is not None else []
            body = []
            for label, r in rows:
                xs = [x for x in own if r(*x)]
                n = [sum(c(*x) for x in xs) for _, c in cols]
                n += [len(xs) - sum(n), len(xs)]
                body.append([text(label)] + ([WAIT] * len(n) if items is None else ['%d' % k for k in n]))
                if items is not None:
                    counts += [{'table': name, 'caption': caption, 'group': g, 'row': label, 'column': c, 'n': k, 'low_agreement': 'yes' if mark else ''} for c, k in zip([c for c, _ in cols] + [NONE, '합계'], n)]
            write(os.path.join(out, '%s_%s.tex' % (name, g)), array('l|' + 'r' * (len(cols) + 1) + '|r', [text(rowname) + mark] + [text(c) for c, _ in cols] + [text(NONE), text('합계')], body))
    return counts


def rates(out, precision=None):
    have = None if precision is None else {(p['group'], p['module']) for p in precision}
    for stage, mod, lines in [(0, *x) for x in RATES.items()] + [(1, *x) for x in STAGE_RATES.items()]:
        for g in [STAGE] if stage else groups_of(mod.lower().replace('-', '')):
            if (precision is None and (stage or mod == 'MA-04b')) or (have is not None and (g, mod) not in have):
                continue
            body = []
            for kind, outcome, label in lines:
                if precision is None:
                    body.append([text(label)] + [WAIT] * 4)
                    continue
                p = next((p for p in precision if (p['group'], p['kind'], p['outcome']) == (g, kind, outcome)), None)
                mark = r'^{\dagger}' if p and p['low_agreement'] else ''
                body.append([text(label) + mark] + (['%d' % p['yes'], '%d' % p['n'], '%.1f' % p['precision_pct'], r'[%.1f,\ %.1f]' % (p['wilson_low'], p['wilson_high'])] if p else [text(NONE)] * 4))
            write(os.path.join(out, '%s_rates_%s.tex' % (mod.lower().replace('-', ''), g)),
                  array('l|rrrc', [text('지표'), text('해당'), text('판정'), text('비율(%)'), text('Wilson 95% 구간')], body))


if __name__ == '__main__':
    matrices(sys.argv[1])
    rates(sys.argv[1])
    print('layout tables', len([f for f in os.listdir(sys.argv[1]) if f.endswith('.tex')]))
