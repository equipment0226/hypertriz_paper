"""Analysis fixed in PROTOCOL section 8 under the shared-prefix design.

usage: python -I analyze.py <manifest.json> <work root> <out dir> [--exclusions exclusions.json]
           [--layout-questions Q-001,Q-004] [--seed 20270101] [--resamples 10000]

<work root>/<question>/ is the work dir of make_batches.py and merge_verdicts.py, with the
grouping judge's replies in groups/<group id>.json. Writes CSV tables, report.md,
tables/<comparison>.csv and .tex, and tables/layout/ with the same tables left empty.
"""
import argparse
import math
import os
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa
from check_verdicts import parse_reply
from latex_tables import COMPARISONS, comparison, layouts
from stats import *  # noqa

CONTRASTS = [  # name, meaning, weights
    ('A-B', '국소 IFR 확장 (깊이 2 자원 켬)', {'A': 1, 'B': -1}),
    ('C-D', '국소 IFR 확장 (깊이 2 자원 끔)', {'C': 1, 'D': -1}),
    ('A-C', '깊이 2 자원 (국소 IFR 켬)', {'A': 1, 'C': -1}),
    ('B-D', '깊이 2 자원 (국소 IFR 끔)', {'B': 1, 'D': -1}),
    ('(A-B)-(C-D)', '교호작용', {'A': 1, 'B': -1, 'C': -1, 'D': 1}),
    ('((A+B)-(C+D))/2', '깊이 2 자원의 주효과', {'A': .5, 'B': .5, 'C': -.5, 'D': -.5}),
    ('((A+C)-(B+D))/2', '국소 IFR의 주효과', {'A': .5, 'C': .5, 'B': -.5, 'D': -.5}),
    ('A-A_r2', '반복 실행의 차이(잡음)', {'A': 1, 'A_r2': -1}),
    ('A-BASE', '워크플로 대 단일 호출', {'A': 1, 'BASE': -1})]
MEASURES = [('useful_principles', '유용 원리 수 (1차)'),
            ('useful_principles_no_known', '유용 원리 수, 알려진 해법 모으기에서만 나온 해법을 뺌'),
            ('useful_principles_before_exclusion', '유용 원리 수, 제외 목록을 적용하지 않음'),
            ('useful_principles_by_criterion', '유용 원리 수, 항목별 다수결 (민감도)'),
            ('useful_principles_mean_grouping', '유용 원리 수, 묶기 회차 평균 (민감도)'),
            ('useful_solutions', '유용 해법 수 (2차)'),
            ('ktok_per_principle_new', '유용 원리 하나당 출력 토큰(천), 재생하지 않은 단계만 (2차)'),
            ('ktok_per_principle_whole', '유용 원리 하나당 출력 토큰(천), 실행 전체'),
            ('principles_per_mtok', '출력 토큰 100만당 유용 원리 수, 실행 전체 (계획서의 표기)')]
# stages that were solved anew on both sides of a comparison; the others use the later start
AFTER_REDEFINITION = ('A-C', 'A-A_r2')
KAPPA_LIMIT = 0.6
CHECKS = ('depth_2_off', 'one_local_problem_per_scope', 'helper_tools', 'input', 'replay')


def fmt(x, d=2):
    if x is None or x == '':
        return '-'
    if isinstance(x, float):
        return ('%.' + str(d) + 'f') % x
    return str(x)


def table(rows, cols):
    """cols: (key, heading[, digits])"""
    out = ['| ' + ' | '.join(c[1] for c in cols) + ' |', '|' + ' --- |' * len(cols)]
    for r in rows:
        out.append('| ' + ' | '.join(fmt(r.get(c[0]), c[2] if len(c) > 2 else 2).replace('|', '/') for c in cols) + ' |')
    return '\n'.join(out) if rows else '(해당하는 자료 없음, n = 0)'


def load_groups(work):
    """Partition of the useful solutions: the grouping round closest to the others."""
    plan = read_json(os.path.join(work, 'private', 'group_batches.json'))
    useful, parts, names, notes = plan['useful'], [], [], []
    if plan.get('missing_accepted'):
        notes.append('%d verdicts did not come after asking twice' % plan['missing_accepted'])
    for b in plan['batches']:
        p = os.path.join(work, 'groups', b['batch'] + '.json')
        if not os.path.exists(p):
            notes.append('grouping round %d has no reply' % b['round'])
            continue
        retry = p[:-5] + '.retry1.json'
        for x in (p, retry):  # the second reply is used only when the first cannot be read
            if os.path.exists(x):
                with open(x, encoding='utf-8-sig', errors='replace') as f:
                    d = parse_reply(f.read())
                if d and isinstance(d.get('groups'), list):
                    break
        if d is None or not isinstance(d.get('groups'), list):
            notes.append('grouping round %d not readable' % b['round'])
            continue
        part, name, dup, strange = {}, {}, 0, 0
        for i, g in enumerate(d['groups']):
            for k in g.get('keys') or [] if isinstance(g, dict) else []:
                if k not in useful:
                    strange += 1
                elif k in part:
                    dup += 1
                else:
                    part[k] = 'P%d' % (i + 1)
                    name['P%d' % (i + 1)] = str(g.get('principle', ''))
        lost = [k for k in useful if k not in part]
        for k in lost:
            part[k], name['alone_' + k] = 'alone_' + k, ''
        if lost or dup or strange:
            notes.append('grouping round %d: %d keys left out (each kept as its own principle), %d listed twice (first kept), %d unknown' % (
                b['round'], len(lost), dup, strange))
        parts.append(part)
        names.append(name)
    if useful and not parts:
        return None, None, [], ['no readable grouping'], None
    if not useful:
        return {}, {}, [], notes, None
    if len(parts) == 1:
        return parts[0], names[0], parts, notes, None
    ari = [[rand_index(x, y, useful) for y in parts] for x in parts]
    closeness = [mean([v for j, v in enumerate(r) if j != i]) for i, r in enumerate(ari)]
    best = closeness.index(max(closeness))
    pairs = [ari[i][j] for i in range(len(parts)) for j in range(i)]
    return parts[best], names[best], parts, notes, mean(pairs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('manifest')
    ap.add_argument('work_root')
    ap.add_argument('out')
    ap.add_argument('--exclusions')
    ap.add_argument('--layout-questions', default='')
    ap.add_argument('--seed', default='20270101')
    ap.add_argument('--resamples', type=int, default=10000)
    a = ap.parse_args()
    man = read_json(a.manifest)
    base = os.path.dirname(os.path.abspath(a.manifest))
    exclude = collections.defaultdict(set)   # (question, run) -> local problem ids
    accepted = collections.defaultdict(set)  # (question, run) -> checks the entry explains
    for e in read_json(a.exclusions)['entries'] if a.exclusions else []:
        exclude[(e['question'], e['condition'])].add(e['local_problem_id'])
        accepted[(e['question'], e['condition'])].update(e.get('accepted_checks') or [])
    left_out = []
    runs, verdicts, principles, origins, notes, overlap, group_rows = [], [], [], [], [], [], []
    val = {}  # (question, run) -> row
    for q in sorted(man['questions']):
        work = os.path.join(a.work_root, q)
        if not os.path.exists(os.path.join(work, 'tables', 'verdicts.csv')):
            notes.append('%s: 심사 표가 없어 뺐다' % q)
            continue
        if not read_json(os.path.join(work, 'private', 'group_batches.json')).get('final'):
            notes.append('%s: 읽지 못한 판정이 남아 있어 뺐다' % q)
            continue
        part, names, parts, gnotes, ari = load_groups(work)
        notes += ['%s: %s' % (q, x) for x in gnotes]
        if part is None:
            notes.append('%s: 원리 묶기가 없어 뺐다' % q)
            continue
        vs = read_csv(os.path.join(work, 'tables', 'verdicts.csv'))
        verdicts += vs
        by_run = collections.defaultdict(list)
        for v in vs:
            by_run[v['run']].append(v)
        out_keys = {v['key'] for v in vs if v['rows'] and set(v['rows'].split()) <= exclude[(q, v['run'])]}
        for r in sorted({r for (x, r), ids in exclude.items() if x == q and ids and r in by_run}):
            x = [v for v in by_run[r] if v['key'] in out_keys]
            left_out.append({'question': q, 'run': r, 'local_problems': ' '.join(sorted(exclude[(q, r)])), 'solutions': len(by_run[r]),
                             'excluded': len(x), 'excluded_useful': sum(v['useful'] == '1' for v in x), 'excluded_ids': ' '.join(v['solution_id'] for v in x)})
        every = {r: [v for v in x if v['useful'] == '1'] for r, x in by_run.items()}
        useful = {r: [v for v in x if v['key'] not in out_keys] for r, x in every.items()}
        primary = {v['key'] for x in useful.values() for v in x}
        sets = {r: {part[v['key']] for v in x} for r, x in useful.items()}
        group_rows.append({'question': q, 'grouped_solutions': len(part), 'useful_solutions': len(primary), 'principles': len({part[k] for k in primary}),
                           'rounds_read': len(parts), 'principles_by_round': ' '.join(str(len({x[k] for k in primary})) for x in parts), 'mean_ari': ari})
        for g in sorted({part[k] for k in primary}, key=natural):
            members = [v for v in vs if v['key'] in primary and part[v['key']] == g]
            principles.append({'question': q, 'principle': g, 'statement': names.get(g, ''), 'solutions': len(members),
                               **{r: sum(v['run'] == r for v in members) for r in RUN_ORDER}, 'keys': ' '.join(v['key'] for v in members)})
        tokens_base = {}
        if man.get('baseline_answers'):
            tokens_base = {r['question']: r for r in read_csv(os.path.join(base, man['baseline_answers']))}
        for r in RUN_ORDER:
            if r not in by_run:
                continue
            by_part = [len({p[v['key']] for v in useful[r]}) for p in parts] or [0]
            row = {'question': q, 'run': r, 'solutions': len(by_run[r]), 'excluded': sum(v['key'] in out_keys for v in by_run[r]), 'useful_solutions': len(useful[r]),
                   'useful_principles': len(sets[r]),
                   'useful_principles_no_known': len({part[v['key']] for v in useful[r] if v['origin_ideation'] != 'known_only'}),
                   'useful_principles_before_exclusion': len({part[v['key']] for v in every[r]}),
                   'useful_principles_by_criterion': len({part[v['key']] for v in by_run[r] if v['useful_by_criterion'] == '1' and v['key'] not in out_keys}),
                   'useful_principles_mean_grouping': mean(by_part), 'principles_lowest_grouping': min(by_part), 'principles_highest_grouping': max(by_part),
                   'usable': 1, 'violations': '', 'accepted': '', 'output_tokens': None}
            if r == 'BASE':
                t = tokens_base.get(q)
                row['output_tokens'] = int(t['output_tokens']) if t else None
                row['violations'] = t['problems'] if t else ''
            else:
                folder = man['questions'][q].get('runs', {}).get(r)
                if folder:
                    folder = os.path.join(base, folder)
                    info, comp = read_json(os.path.join(folder, 'run.json')), read_json(os.path.join(folder, 'compliance.json'))
                    row['output_tokens'] = info.get('output_tokens_total')
                    bad = [c for c in CHECKS if (comp.get(c) or {}).get('verdict') == 'violation']
                    if r != 'A' and 'replay' not in comp:
                        bad.append('no replay check')
                    if not (info.get('models') or {}).get('only_expected_model', True):
                        bad.append('model')
                    if not info.get('looks_complete'):
                        bad.append('run not finished')
                    row['violations'] = ' '.join(bad)
                    row['accepted'] = ' '.join(c for c in bad if c in accepted[(q, r)])
                    if {'replay', 'no replay check', 'model', 'input'} & (set(bad) - accepted[(q, r)]):
                        row['usable'] = 0  # void by the protocol; other violations are flagged only
                else:
                    row['violations'] = 'no run folder given'
            path = man['questions'][q].get('tokens', {}).get(r)
            part_tokens = read_json(os.path.join(base, path)) if path else {}
            for k, t in (('whole', row['output_tokens']), ('after_redefinition', part_tokens.get('without_redefinition')),
                         ('after_analysis', part_tokens.get('without_redefinition_and_analysis'))):
                row['tokens_' + k] = t
                row['ktok_per_principle_' + k] = t / 1000 / row['useful_principles'] if t and row['useful_principles'] else None
            row['principles_per_mtok'] = row['useful_principles'] / row['output_tokens'] * 1e6 if row['output_tokens'] else None
            runs.append(row)
            val[(q, r)] = row
        # origin of the principles inside a run that has added local problems
        for r, without in (('A', 'B'), ('A_r2', 'B'), ('C', 'D')):
            if r not in by_run:
                continue
            for field, label in (('origin', 'all tracks'), ('origin_ideation', 'known solutions left out')):
                c, again = collections.Counter(), 0
                for g in sets[r]:
                    kinds = {v[field] for v in useful[r] if part[v['key']] == g} - {'known_only'}
                    k = 'known_only' if not kinds else kinds.pop() if len(kinds) == 1 else 'unknown' if 'unknown' in kinds else 'both'
                    c[k] += 1
                    again += k == 'added' and g in sets.get(without, set())
                origins.append({'question': q, 'run': r, 'tracks': label, 'n_principles': len(sets[r]), 'added_only': c['added'],
                                'original_only': c['original'], 'both': c['both'], 'known_only': c['known_only'], 'unknown': c['unknown'],
                                'compared_run': without if without in by_run else '', 'added_only_found_there': again if without in by_run else None})
        if 'A' in by_run and 'A_r2' in by_run:
            x, y = sets['A'], sets['A_r2']
            m, u = len(x & y), len(x | y)
            est, se = chapman(len(x), len(y), m)
            overlap.append({'question': q, 'A': len(x), 'A_r2': len(y), 'shared': m, 'jaccard': m / u if u else None,
                            'estimated_total': est if x and y else None, 'se': se if x and y else None,
                            'share_found_by_A': min(1.0, len(x) / est) if x and y and est else None,
                            'share_found_by_both_runs': min(1.0, u / est) if x and y and est else None,
                            'seen_in_all_runs': len(set().union(*[s for r, s in sets.items() if r != 'BASE']))})

    questions = sorted({q for q, _ in val})

    def noise_counts(name, x):
        x = [p for p in x if p['noise'] is not None]
        if name == 'A-A_r2':
            return {'noise_n': len(x), 'beyond_noise': None, 'beyond_scaled_noise': None}
        return {'noise_n': len(x), 'beyond_noise': sum(not p['within_noise'] for p in x), 'beyond_scaled_noise': sum(not p['within_scaled_noise'] for p in x)}

    usable = lambda q, r, strict: (q, r) in val and val[(q, r)]['usable'] and not (strict and val[(q, r)]['violations'])

    def contrast(measure, strict):
        rows, per_q = [], []
        four = [q for q in questions if all(usable(q, r, strict) for r in 'ABCD')]
        noise_q = [q for q in questions if usable(q, 'A', strict) and usable(q, 'A_r2', strict)]
        gap = lambda q, r, f: val[(q, r)][f]
        for name, meaning, w in CONTRASTS:
            f = measure
            if measure == 'ktok_per_principle_new':
                f = 'ktok_per_principle_' + ('whole' if 'BASE' in w else 'after_redefinition' if name in AFTER_REDEFINITION else 'after_analysis')
            noise = {q: abs(gap(q, 'A', f) - gap(q, 'A_r2', f)) for q in noise_q if None not in (gap(q, 'A', f), gap(q, 'A_r2', f))}
            # supplementary: with independent runs of equal variance, noise grows with the root of
            # the summed squared weights; A - A_r2 has 2
            scale = math.sqrt(sum(x * x for x in w.values()) / 2)
            qs = [q for q in questions if all(usable(q, r, strict) for r in w)]
            if not ({'A_r2', 'BASE'} & set(w)):
                qs = four  # the protocol analyses only questions with all four conditions
            d = []
            for q in qs:
                v = {r: val[(q, r)].get(f) for r in w}
                if None in v.values():
                    continue
                x = sum(w[r] * v[r] for r in w)
                d.append(x)
                left = [k for k in w if w[k] > 0]
                if name == '(A-B)-(C-D)':
                    sides = v['A'] - v['B'], v['C'] - v['D']
                else:
                    sides = sum(w[k] * v[k] for k in left), -sum(w[k] * v[k] for k in w if k not in left)
                per_q.append({'measure': measure, 'contrast': name, 'question': q, 'left': sides[0], 'right': sides[1], 'difference': x, 'noise': noise.get(q),
                              'within_noise': '' if q not in noise else int(abs(x) <= noise[q]), 'scaled_noise': noise[q] * scale if q in noise else None,
                              'within_scaled_noise': '' if q not in noise else int(abs(x) <= noise[q] * scale)})
            ci = bootstrap(d, a.resamples, '%s|%s|%s' % (a.seed, measure, name))
            rows.append({'measure': measure, 'contrast': name, 'meaning': meaning, 'n': len(d), 'mean': mean(d), 'median': median(d),
                         'up': sum(x > 0 for x in d), 'same': sum(x == 0 for x in d), 'down': sum(x < 0 for x in d),
                         'ci_low': ci[0] if ci else None, 'ci_high': ci[1] if ci else None, 'p_sign_flip': sign_flip(d), 'p_sign': sign_test(d),
                         **noise_counts(name, [p for p in per_q if p['contrast'] == name])})
        return rows, per_q

    all_rows, all_q = [], []
    for m, _ in MEASURES:
        r, p = contrast(m, False)
        all_rows += [{'set': 'all usable runs', **x} for x in r]
        all_q += [{'set': 'all usable runs', **x} for x in p]
    strict_rows, p = contrast('useful_principles', True)
    all_rows += [{'set': 'runs without any violation', **x} for x in strict_rows]
    all_q += [{'set': 'runs without any violation', **x} for x in p]

    # judge reliability
    rn = max([int(k[8:]) for v in verdicts for k in v if k.startswith('useful_r')] or [0])
    rel = []
    for c in ('G', 'C', 'M', 'useful'):
        t = []
        for v in verdicts:
            x = [v['%s_r%d' % (c, r)] for r in range(1, rn + 1)]
            if '' not in x:
                t.append((x, v))
        f = fleiss([collections.Counter(x) for x, _ in t]) if rn > 1 else None
        rel.append({'criterion': c, 'n_solutions': len(t), 'rounds': rn, 'all_rounds_agree': mean([float(len(set(x)) == 1) for x, _ in t]),
                    'observed_agreement': f and f['observed'], 'chance_agreement': f and f['expected'], 'fleiss_kappa': f and f['kappa']})
    weak = [r['criterion'] for r in rel if r['fleiss_kappa'] is not None and r['fleiss_kappa'] < KAPPA_LIMIT]
    flag = '주의: Fleiss 카파가 %.1f보다 낮은 항목: %s. 이 표의 유용 판정은 그 항목을 쓴다.' % (KAPPA_LIMIT, ', '.join(weak)) if weak else ''
    for r in rel:
        r['below_limit'] = int(r['criterion'] in weak)
    for x in (runs, all_rows, all_q, principles, origins, overlap, group_rows, left_out):
        for r in x:
            r['weak_criteria'] = ' '.join(weak)
    order, third = [], []
    for i in range(1, rn + 1):
        for j in range(i + 1, rn + 1):
            x = [(v['useful_r%d' % i], v['useful_r%d' % j], (int(v['pos_r%d' % i]) - 1) / max(1, int(v['size_r%d' % i]) - 1),
                  (int(v['pos_r%d' % j]) - 1) / max(1, int(v['size_r%d' % j]) - 1)) for v in verdicts if v['useful_r%d' % i] and v['useful_r%d' % j]]
            order.append({'rounds': '%d-%d' % (i, j), 'n_solutions': len(x), 'kept': mean([float(s[0] == s[1]) for s in x]),
                          'useful_first': mean([float(s[0]) for s in x]), 'useful_second': mean([float(s[1]) for s in x]),
                          'r_position_shift': correlation([s[3] - s[2] for s in x], [float(s[1]) - float(s[0]) for s in x])})
    spots = collections.defaultdict(list)
    for v in verdicts:
        for r in range(1, rn + 1):
            if v['useful_r%d' % r]:
                spots[min(2, 3 * (int(v['pos_r%d' % r]) - 1) // int(v['size_r%d' % r]))].append(float(v['useful_r%d' % r]))
    for k, n in enumerate(('앞 1/3', '가운데 1/3', '뒤 1/3')):
        third.append({'place': n, 'n_verdicts': len(spots[k]), 'useful_rate': mean(spots[k])})
    length = []
    for n, x in (('전체', verdicts), ('워크플로', [v for v in verdicts if v['run'] != 'BASE']), ('단일 호출', [v for v in verdicts if v['run'] == 'BASE'])):
        length.append({'source': n, 'n_solutions': len(x), 'mean_chars': mean([float(v['chars_shown']) for v in x]),
                       'useful_rate': mean([float(v['useful']) for v in x]),
                       'r_useful_length': correlation([float(v['chars_shown']) for v in x], [float(v['useful']) for v in x]),
                       'texts_cut': sum(bool(v['cut']) for v in x), 'leftover_words': sum(bool(v['leak_words']) for v in x)})

    out = a.out
    for name, rows in (('runs', runs), ('contrasts', all_rows), ('differences_by_question', all_q), ('principles', principles),
                       ('origin', origins), ('overlap', overlap), ('grouping', group_rows), ('exclusions', left_out), ('judge_agreement', rel),
                       ('judge_order', order), ('judge_position', third), ('judge_length', length)):
        write_csv(os.path.join(out, name + '.csv'), rows)

    cells = {(p['contrast'], p['question']): p for p in all_q if p['measure'] == 'useful_principles' and p['set'] == 'all usable runs'}
    totals = {r['contrast']: r for r in all_rows if r['measure'] == 'useful_principles' and r['set'] == 'all usable runs'}
    for c in COMPARISONS:
        comparison(os.path.join(out, 'tables'), c, [cells[(c[1], q)] for q in questions if (c[1], q) in cells], totals[c[1]], flag, man.get('synthetic'))
    layouts(os.path.join(out, 'tables', 'layout'), [x for x in a.layout_questions.split(',') if x] or sorted(man['questions']))

    flagged = [flag, ''] if flag else []
    L = ['# 대조 실험의 심사 결과', '']
    if man.get('synthetic'):
        L += ['**모의 판정으로 만든 시험 보고서다. 실제 심사 결과가 아니다.**', '']
    L += ['사람 평가자 대조(E-10)가 끝나기 전의 예비 결과다. 문항 수 n = %d, 심사한 해법 수 n = %d, 심사 회차 %d.' % (len(questions), len(verdicts), rn), '']
    L += ['## 1. 실행별 결과', '', 'n = 실행 %d건. 쓸 수 있음이 0인 실행은 재생한 답이 다르거나 모델·입력이 달라 모든 분석에서 뺀다.' % len(runs), '',
          table(runs, [('question', '문항'), ('run', '실행'), ('solutions', '해법'), ('useful_solutions', '유용 해법'), ('useful_principles', '유용 원리'),
                       ('excluded', '제외한 해법'), ('output_tokens', '출력 토큰'), ('tokens_after_analysis', '분석 뒤 단계의 토큰'), ('usable', '쓸 수 있음'), ('violations', '어긴 점검'), ('accepted', '제외 목록이 설명하는 점검')]), '', *flagged,
          '제외 목록:', '', table(left_out, [('question', '문항'), ('run', '실행'), ('local_problems', '국소 문제'), ('solutions', '해법'), ('excluded', '제외'), ('excluded_useful', '제외한 유용 해법')]), '',
          '토큰은 비교하는 두 실행이 모두 새로 푼 단계만 센다. A 대 C와 A 대 A 반복은 문제 재정의 뒤, 나머지 조건 사이의 비교는 문제 확장 분석 뒤, 단일 호출과의 비교는 실행 전체다. '
          '단계별 토큰은 작업자가 답을 낼 때까지 쓴 출력 토큰을 그때 낸 답들의 글자 수로 나누어 어림한 값이다.', '']
    for i, (m, title) in enumerate(MEASURES, 2):
        L += ['## %d. %s' % (i, title), '', table([r for r in all_rows if r['measure'] == m and r['set'] == 'all usable runs'], CONTRAST_COLS), '', *flagged]
    k = len(MEASURES) + 2
    L += ['구간은 문항을 %d회 다시 뽑은 백분위수 95%% 구간이다(n이 3보다 작으면 내지 않음). 순열 검정은 차이의 부호를 바꾸는 모든 경우를 센다. '
          '잡음 기준은 같은 문항의 |A − A 반복|이고, 차이의 절댓값이 이보다 큰 문항을 센다. 보정한 기준은 여기에 √(가중치 제곱합 / 2)을 곱한 참고값으로(교호작용 1.41배, 주효과 0.71배), '
          '모든 조건의 실행 간 분산이 같고 실행이 서로 독립이라고 가정한다. n = 6에서 양측 부호 검정이 낼 수 있는 가장 작은 확률은 0.03125다.' % a.resamples, '',
          '## %d. 점검을 모두 지킨 실행만 쓴 1차 변수' % k, '', table(strict_rows, CONTRAST_COLS), '', *flagged,
          '## %d. A와 A 반복의 겹침과 원리 수 추정' % (k + 1), '', 'n = 문항 %d개.' % len(overlap), '',
          table(overlap, [('question', '문항'), ('A', 'A'), ('A_r2', 'A 반복'), ('shared', '겹침'), ('jaccard', '자카드'), ('estimated_total', '추정 전체 원리 수', 1),
                          ('se', '표준오차', 1), ('share_found_by_A', 'A가 찾은 비율'), ('share_found_by_both_runs', '두 실행이 찾은 비율'), ('seen_in_all_runs', '모든 실행에서 본 원리')]), '', *flagged,
          '추정은 링컨–피터슨 식에 채프먼 보정을 쓴 값 (A + 1)(A반복 + 1)/(겹침 + 1) − 1이다. 네 가지를 가정한다: 원리의 모집단이 두 실행에서 같다, 두 실행이 서로 독립이다, '
          '모든 원리가 뽑힐 확률이 같다, 같은 원리를 틀리지 않고 알아본다. 두 실행은 문제 재정의의 답과 모델이 같고 쉽게 떠오르는 원리일수록 두 번 다 나오므로 둘째와 셋째 가정은 어긋난다. '
          '두 어긋남은 모두 전체 수를 실제보다 작게 잡는 쪽이라, 추정값은 하한으로, 찾은 비율은 상한으로 읽는다.', '',
          '## %d. 실행 안에서 본 유용 원리의 기원' % (k + 2), '', 'n = 실행 %d건(집계 방식마다 한 줄).' % (len(origins) // 2), '',
          table(origins, [('question', '문항'), ('run', '실행'), ('tracks', '센 트랙'), ('n_principles', '유용 원리'), ('added_only', '더한 쌍에서만'), ('original_only', '원래 쌍에서만'),
                          ('both', '둘 다'), ('known_only', '알려진 해법에서만'), ('unknown', '모름'), ('compared_run', '견준 실행'), ('added_only_found_there', '더한 쌍에서만 나온 원리 가운데 거기서도 나온 수')]), '', *flagged,
          '알려진 해법 모으기는 국소 문제마다 돌지 않고 범위마다 한 번 돌므로 원래 쌍으로 세고, 그 트랙을 뺀 집계를 함께 둔다.', '',
          '## %d. 심사의 신뢰도' % (k + 3), '', table(rel, [('criterion', '항목'), ('n_solutions', 'n(해법)'), ('rounds', '회차'), ('all_rounds_agree', '모든 회차 일치'),
                                                      ('observed_agreement', '관찰 일치도'), ('chance_agreement', '우연 일치도'), ('fleiss_kappa', 'Fleiss κ'), ('below_limit', '0.6 미만')]), '',
          '순서를 바꾼 회차 사이에서 유용 판정이 유지된 비율:', '',
          table(order, [('rounds', '회차 쌍'), ('n_solutions', 'n(해법)'), ('kept', '유지된 비율'), ('useful_first', '앞 회차 유용 비율'), ('useful_second', '뒤 회차 유용 비율'),
                        ('r_position_shift', '자리 이동과 판정 변화의 상관')]), '',
          table(third, [('place', '묶음 안의 자리'), ('n_verdicts', 'n(판정)'), ('useful_rate', '유용 비율')]), '',
          table(length, [('source', '출처'), ('n_solutions', 'n(해법)'), ('mean_chars', '평균 글자 수', 0), ('useful_rate', '유용 비율'), ('r_useful_length', '글자 수와 유용 판정의 점이연 상관'),
                         ('texts_cut', '길이 한도에 잘린 해법'), ('leftover_words', '워크플로 용어가 남은 해법')]), '',
          '원리 묶기:', '', table(group_rows, [('question', '문항'), ('grouped_solutions', '묶은 해법'), ('useful_solutions', 'n(유용 해법)'), ('principles', '원리'), ('rounds_read', '묶기 회차'),
                                              ('principles_by_round', '회차별 원리 수'), ('mean_ari', '회차 사이 조정 랜드 지수')]), '', *flagged,
          table(runs, [('question', '문항'), ('run', '실행'), ('useful_principles', '쓴 묶음의 유용 원리'), ('principles_lowest_grouping', '세 묶기의 최소'), ('principles_highest_grouping', '세 묶기의 최대')]), '', *flagged,
          '## %d. 빠진 자료와 메모' % (k + 4), ''] + (['- ' + x for x in notes] or ['- 없음']) + ['']
    write_text(os.path.join(out, 'report.md'), '\n'.join(L))
    print('%d questions, %d runs, %d solutions; %d notes' % (len(questions), len(runs), len(verdicts), len(notes)))


CONTRAST_COLS = [('contrast', '대비'), ('meaning', '뜻'), ('n', 'n(문항)'), ('mean', '평균'), ('median', '중앙값'), ('up', '증가'), ('same', '같음'), ('down', '감소'),
                 ('ci_low', '95% 하한'), ('ci_high', '95% 상한'), ('p_sign_flip', '순열 p', 4), ('p_sign', '부호 p', 4), ('noise_n', 'n(잡음을 잰 문항)'), ('beyond_noise', '잡음을 넘은 문항'), ('beyond_scaled_noise', '보정한 잡음을 넘은 문항')]

if __name__ == '__main__':
    main()
