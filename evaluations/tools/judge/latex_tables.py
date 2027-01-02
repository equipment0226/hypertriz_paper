"""Comparison tables as CSV and as a LaTeX array that KaTeX and LaTeX math mode both read.

Used by analyze.py. Run alone it writes empty layouts:
  python -I latex_tables.py <out dir> <question> [<question> ...]
"""
import os
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa

PENDING = '측정 진행 중'
COMPARISONS = [  # file name, contrast in analyze.py, left and right heading, title
    ('A_vs_A_repeat', 'A-A_r2', 'A', 'A 반복', '같은 조건을 반복했을 때의 차이'),
    ('A_vs_B', 'A-B', 'A', 'B', '국소 IFR 확장의 효과 (깊이 2 자원 켬)'),
    ('A_vs_C', 'A-C', 'A', 'C', '깊이 2 자원의 효과 (국소 IFR 켬)'),
    ('B_vs_D', 'B-D', 'B', 'D', '깊이 2 자원의 효과 (국소 IFR 끔)'),
    ('C_vs_D', 'C-D', 'C', 'D', '국소 IFR 확장의 효과 (깊이 2 자원 끔)'),
    ('interaction', '(A-B)-(C-D)', 'A - B', 'C - D', '두 확장의 교호작용'),
    ('A_vs_single_call', 'A-BASE', 'A', '단일 호출', '워크플로와 단일 호출의 차이')]


def text(s):
    for a, b in (('\\', ''), ('%', '\\%'), ('&', '\\&'), ('#', '\\#'), ('_', '\\_'), ('$', '\\$')):
        s = s.replace(a, b)
    return '\\text{%s}' % s


def number(x, digits=None):
    if x is None:
        return '\\text{-}'
    if digits is None:
        digits = 0 if float(x).is_integer() else 2
    return '%.*f' % (digits, x)


def signed(x, digits=None):
    return number(x, digits) if x is None or x <= 0 else '+' + number(x, digits)


def comparison(folder, comp, rows, total, flag='', synthetic=False):
    """rows: question, left, right, difference, noise; total: the contrast row, or None for a layout."""
    name, _, left, right, title = comp
    wait = text(PENDING)
    csv_rows, body = [], []
    for r in rows:
        cells = [wait] * 4 if total is None else [number(r['left']), number(r['right']), signed(r['difference']), number(r['noise'])]
        body.append(' & '.join([text(r['question'])] + cells) + ' \\\\')
        csv_rows.append({'row': r['question'], **{k: PENDING if total is None else r[k] for k in ('left', 'right', 'difference', 'noise')}})
    if total is None:
        end = [('문항 평균의 차이', wait), ('95% 부트스트랩 구간', wait), ('증가 / 같음 / 감소 문항 수', wait), ('정확 부호 검정 p', wait), ('반복 차이를 넘은 문항 수', wait)]
    else:
        ci = None if total['ci_low'] is None else '[%s,\\ %s]' % (signed(total['ci_low'], 2), signed(total['ci_high'], 2))
        end = [('문항 평균의 차이', signed(total['mean'], 2)), ('95% 부트스트랩 구간', ci or text('문항이 3개보다 적어 내지 않음')),
               ('증가 / 같음 / 감소 문항 수', '%d / %d / %d' % (total['up'], total['same'], total['down'])),
               ('정확 부호 검정 p', number(total['p_sign'], 4)),
               ('반복 차이를 넘은 문항 수', text('해당 없음') if comp[1] == 'A-A_r2' else '%d / %d' % (total['beyond_noise'], total['noise_n']))]
    csv_rows += [{'row': k, 'difference': PENDING if total is None else re.sub(r'\\text\{(.*?)\}', r'\1', v).replace('\\ ', ' ')} for k, v in end]
    L = ['\\begin{array}{lrrrr}', '\\hline',
         ' & '.join([text('문항'), text(left), text(right), text('차이'), text('반복 차이')]) + ' \\\\', '\\hline'] + body + ['\\hline']
    L += ['%s & & & %s & \\\\' % (text(k), v) for k, v in end]
    L += ['\\hline', '\\end{array}']
    notes = ['% ' + title + '. 단위: 문항별 유용 원리 수. 차이 = 왼쪽 - 오른쪽. 반복 차이 = |A - A 반복|.']
    if synthetic:
        notes.append('% 모의 판정으로 만든 시험 표다. 실제 결과가 아니다.')
    if flag:  # shown inside the table, so that it cannot be lost when the table is copied
        L[-1:] = ['\\rlap{%s} & & & & \\\\' % text(flag), '\\end{array}']
        csv_rows.append({'row': flag})
    write_csv(os.path.join(folder, name + '.csv'), csv_rows, ['row', 'left', 'right', 'difference', 'noise'])
    write_text(os.path.join(folder, name + '.tex'), '\n'.join(notes + L) + '\n')


def layouts(folder, questions):
    for c in COMPARISONS:
        comparison(folder, c, [{'question': q} for q in questions], None)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    layouts(sys.argv[1], sys.argv[2:])
