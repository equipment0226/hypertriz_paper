"""One row per attempt: which checks it passed and whether it may enter the analysis.

usage:
  python -I eval_eligibility.py list  <attempts.tsv> <sessions folder> <folder of the replay lists' paths>
  python -I eval_eligibility.py table <attempts.tsv> <collected root> <folder of the replay lists' paths>
            <exceptions.json> <agent definitions> <baseline folder> <out folder>

list  prints the list file of eval_collect_all.sh.
table writes eligibility.csv and eligibility.md. Runs are named by their server run id only.
An attempt is eligible when it is the selected one, every check passed (or is explained by an
exception bound to that run id), and the runs its replay list came from are the selected ones.
"""
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'judge')]
import make_replay as M
from judge_lib import *  # noqa

ARM = {('A', 2): 'a', ('B', 1): 'b', ('C', 1): 'c', ('D', 1): 'd'}
COLUMNS = ['question', 'condition', 'repeat', 'attempt', 'run_id', 'selected', 'why_discarded', 'eligible', 'reasons', 'flags', 'completion', 'server_completion_response',
           'orders_accepted', 'orders_issued', 'orders_failed', 'orders_not_settled', 'input', 'settings', 'models', 'replay_worker', 'replay_worker_model', 'replay_worker_role',
           'replay_worker_inside_list', 'replay_worker_outside_list', 'generating_helpers', 'generating_models', 'agent_definition_equals_list', 'helper_tools', 'replay', 'replay_identical', 'replay_list_against_source',
           'depth_2_off', 'one_local_problem_per_scope', 'local_problems_original', 'local_problems_added', 'orders_on_added_pairs', 'helpers', 'helpers_with_memory_index', 'memory_index_chars_min',
           'memory_index_chars_max', 'raw_ideas', 'raw_ideas_closing_line', 'families_final_level', 'closing_line_unique_solutions', 'ids_offered_for_selection', 'output_tokens']


def attempts(path):
    with open(path, encoding='utf-8') as f:
        rows = [x.rstrip('\r\n').split('\t') for x in f if x.strip() and not x.startswith('#')]
    return [{k: '' if v == '-' else v for k, v in zip(rows[0], r)} for r in rows[1:]]


def agent_list(path):
    """[(stage, label, answer)] embedded in a replay-worker definition."""
    with open(path, encoding='utf-8') as f:
        t = f.read()
    return [{'stage': s, 'label': lab, 'answer': json.loads(body)} for s, lab, body in
            re.findall(r'^### \d+\. 단계: (.+?) / 표지: (\S+)\n```json\n(.*?)\n```', t, re.M | re.S)]


def text(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ('list', 'table'):
        sys.exit(__doc__)
    if sys.argv[1] == 'list':
        rows, sessions, work = attempts(sys.argv[2]), sys.argv[3], sys.argv[4]
        for r in rows:
            print('|'.join(['%s/%s' % (sessions, r['name']), r['question'], r['condition'], r['repeat'], '%s/%s' % (work, r['replay']) if r['replay'] else '', r['attempt'], r['agent']]))
        return
    tsv, root, work, exc_path, agents, baseline, out = sys.argv[2:9]
    exc = read_exceptions(exc_path)
    notes = exc.get('source_notes') or {}
    rows, folders, chosen = attempts(tsv), {}, {}
    for r in rows:
        own = '%s_%s_r%s_a%s_' % (r['question'], r['condition'], r['repeat'], r['attempt'])
        hit = [p for p in glob.glob(os.path.join(glob.escape(root), own + '*')) if os.path.isfile(os.path.join(p, 'run.json'))]
        if len(hit) > 1:
            sys.exit('two collected runs for one attempt: ' + own)
        r['folder'] = hit[0] if hit else None
        if hit and r['selected'] == '1':
            k = (r['question'], r['condition'], int(r['repeat']))
            if k in chosen:
                sys.exit('two selected attempts for %s %s %d' % k)
            chosen[k] = hit[0]
    table, clean = [], {}
    for r in rows:
        q, cond, rep = r['question'], r['condition'], int(r['repeat'])
        t = {'question': q, 'condition': cond, 'repeat': rep, 'attempt': r['attempt'], 'selected': 'selected' if r['selected'] == '1' else 'discarded', 'why_discarded': r['why_discarded']}
        table.append(t)
        reasons, flags = [], []
        if r['selected'] != '1':
            reasons.append('discarded: ' + r['why_discarded'])
        if not r['folder']:
            t.update(run_id='', eligible='no', reasons='; '.join(reasons + ['no session record collected']), flags='')
            continue
        info, comp, summ = (read_json(os.path.join(r['folder'], n + '.json')) for n in ('run', 'compliance', 'summary'))
        st = run_state(info, comp, exc)
        if cond + str(rep) != 'A1' and not r['replay']:
            st['replay'] = ('fail', ['no replay list: the run does not share the first stages'])
        for c in RUN_CHECKS:
            if st[c][0] == 'fail':
                reasons.append('%s (%s)' % (c, '; '.join(st[c][1][:6]) + (' and %d more' % (len(st[c][1]) - 6) if len(st[c][1]) > 6 else '')))
            elif st[c][0] == 'excepted':
                flags.append('exception for this run id, %s: %s' % (c, '; '.join(st[c][1])))
        roles = comp['models']['helpers']
        rw = [x for x in roles if x['role'] != 'generate']
        gen = [x for x in roles if x['role'] != 'replay']
        source = same_def = ''
        if r['replay']:
            ref = read_json(os.path.join(work, r['replay']))
            arm = ARM[(cond, rep)]
            s_key, b_key = (q, M.KIND_OF_ARM[arm][1], 1), (q, 'A', 1)
            if s_key not in chosen or b_key not in chosen:
                source = 'source run not collected'
            else:
                a, b = M.load(chosen[s_key]), M.load(chosen[b_key])
                bad = M.check_source(arm, ref.get('kind'), a, b)
                if ref.get('source_run') != a['run']['run_id']:
                    bad.append('the list names %s, the selected source run is %s' % (ref.get('source_run'), a['run']['run_id']))
                try:
                    want, seen, _ = M.expected_entries(M.KIND_OF_ARM[arm][0], a, b, notes.get('allow_inside') or [], notes.get('keep_sole') or [])
                    bad += M.compare_list(ref, want)
                    fixed = [x.split()[-1] for x in seen if x.startswith('inside')]
                    if fixed:
                        flags.append('repaired source: %s of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed' % ' '.join(fixed))
                except M.Refused as e:
                    bad.append(str(e))
                reader = '%s Q1: missing from the list' % M.READER
                if reader in bad:
                    bad.remove(reader)
                    flags.append('the list lacks the reader-needs stage, so this run answered it anew')
                source = 'equal' if not bad else '; '.join(bad)
                if bad and r['selected'] == '1':
                    reasons.append('replay list against source (%s)' % source)
            p = os.path.join(agents, r['agent'] + '.md')
            if os.path.exists(p):
                same_def = 'yes' if sorted(map(text, agent_list(p))) == sorted(text({k: e[k] for k in ('stage', 'label', 'answer')}) for e in ref['entries']) else 'no'
                if same_def == 'no' and r['selected'] == '1':
                    flags.append('the agent definition on disk does not hold the same list')
        for x in rw:
            if x['role'] == 'both':
                flags.append('the replay worker %s went on to solve %d orders outside the list (model %s)' % (x['name'], x['accepted_outside_list'], ' '.join(x['models'])))
        an = info['anomalies']
        if an['accepted_answers_with_two_possible_texts']:
            flags.append('two possible texts for accepted orders: ' + ' '.join(an['accepted_answers_with_two_possible_texts']))
        raw = summ['raw_ideas']
        if raw['closing_line'] is not None and raw['closing_line'] != raw['total']:
            flags.append('raw ideas collected %d, closing line %d' % (raw['total'], raw['closing_line']))
        mi, done = info['memory_index'], info['completion']
        if mi['chars_min'] != mi['chars_max'] or (mi['helpers_without'] and mi['helpers_with']):
            flags.append('memory index differs between helpers')
        ex = summ['expansion']
        t.update(run_id=info['run_id'], completion=st['completion'][0], server_completion_response='yes' if done['server_completion_response'] else 'no',
                 orders_accepted=info['orders']['accepted'], orders_issued=info['orders']['issued'], orders_failed=info['orders']['failed'], orders_not_settled=info['orders']['open'],
                 input=st['input'][0], settings=st['settings'][0], models=st['models'][0], replay_worker=' '.join(x['name'] for x in rw),
                 replay_worker_model=' '.join(sorted({m for x in rw for m in x['models']})), replay_worker_role=' '.join(x['role'] for x in rw),
                 replay_worker_inside_list=sum(x['identical_to_list'] for x in rw) if rw else '', replay_worker_outside_list=sum(x['accepted_outside_list'] for x in rw) if rw else '',
                 generating_helpers=len(gen), generating_models=' '.join(sorted({m for x in gen for m in x['models']} | set(comp['models']['lead_models']))),
                 agent_definition_equals_list=same_def, helper_tools=st['helper_tools'][0], replay=st['replay'][0],
                 replay_identical='%d of %d' % (comp['replay']['identical'], comp['replay']['compared']) if 'replay' in comp else '', replay_list_against_source=source,
                 depth_2_off=st['depth_2_off'][0], one_local_problem_per_scope=st['one_local_problem_per_scope'][0], local_problems_original=ex['local_problems_base'],
                 local_problems_added=ex['local_problems_added'], orders_on_added_pairs=comp['one_local_problem_per_scope']['orders_spent_on_added_pairs'], helpers=info['helper_count'],
                 helpers_with_memory_index=mi['helpers_with'], memory_index_chars_min=mi['chars_min'], memory_index_chars_max=mi['chars_max'], raw_ideas=raw['total'], raw_ideas_closing_line=raw['closing_line'],
                 families_final_level=summ['merging']['families_final_level'], closing_line_unique_solutions=summ['merging']['closing_line_unique_solutions'],
                 ids_offered_for_selection=summ['merging']['ids_offered_for_selection'], output_tokens=info['output_tokens_total'],
                 eligible='no' if reasons else 'yes', reasons='; '.join(reasons), flags='; '.join(flags))
        if r['selected'] == '1':
            clean[(q, cond, rep)] = t
    for t in table:  # a run stands on its source runs
        if t['eligible'] == 'yes' and (t['condition'], t['repeat']) != ('A', 1):
            need = [(t['question'], 'A', 1)] + ([(t['question'], 'C', 1)] if t['condition'] == 'D' else [])
            lost = [k[1] for k in need if clean.get(k, {}).get('eligible') != 'yes']
            if lost:
                t.update(eligible='no', reasons='its source run %s is not eligible' % ', '.join(lost))
    ok_base = baseline_ok(baseline, sorted({r['question'] for r in rows}))
    for q in dict.fromkeys(r['question'] for r in rows):
        why = ok_base[q]
        table.append({'question': q, 'condition': 'BASE', 'repeat': 1, 'attempt': 1, 'run_id': 'single call', 'selected': 'selected', 'eligible': 'yes' if not why else 'no', 'reasons': why})
    order = list(dict.fromkeys(r['question'] for r in rows))
    table.sort(key=lambda t: (order.index(t['question']), 'ABCDZ'.index(t['condition'][0] if t['condition'] != 'BASE' else 'Z'), int(t['repeat']), int(t['attempt'])))
    write_csv(os.path.join(out, 'eligibility.csv'), [{c: t.get(c, '') if t.get(c) is not None else '' for c in COLUMNS} for t in table], COLUMNS)

    cell = lambda v: str('' if v is None else v).replace('|', '/')
    grid = lambda head, body: ['| ' + ' | '.join(head) + ' |', '|' + ' --- |' * len(head)] + ['| ' + ' | '.join(cell(x) for x in b) + ' |' for b in body] + ['']
    label = lambda t: t['condition'] + ('_r2' if str(t['repeat']) == '2' else '')
    L = ['# Eligibility of the A/B runs', '', 'One row per attempt. Runs are named by the server run id. Every number comes from eligibility.csv, written by eval_eligibility.py from the collected runs.', '',
         '## Selected runs', '']
    L += grid(['question', *RUN_ORDER], [[q] + [next((('eligible' if t['eligible'] == 'yes' else 'not finished' if t.get('server_completion_response') == 'no' else 'not eligible')
                                                     for t in table if t['question'] == q and label(t) == c and t['selected'] == 'selected'), 'not started') for c in RUN_ORDER] for q in order])
    L += ['## Every attempt', ''] + grid(['question', 'run', 'attempt', 'run id', 'selected', 'eligible', 'reasons', 'flags'],
                                        [[t['question'], label(t), t['attempt'], t['run_id'], t['selected'], t['eligible'], t.get('reasons'), t.get('flags')] for t in table])
    some = [t for t in table if t.get('completion')]
    L += ['## Checks', ''] + grid(['run id', 'question', 'run', 'completion', 'input', 'settings', 'models', 'tools', 'replay', 'identical', 'list against source', 'depth', 'one pair per scope', 'orders on added pairs'],
                                  [[t['run_id'], t['question'], label(t), t['completion'], t['input'], t['settings'], t['models'], t['helper_tools'], t['replay'], t['replay_identical'],
                                    t['replay_list_against_source'], t['depth_2_off'], t['one_local_problem_per_scope'], t['orders_on_added_pairs']] for t in some])
    L += ['## Models by role, and the memory index', '', 'inside and outside: accepted orders of the replay worker that are in the replay list and outside it. The index is the workspace\'s auto-memory list in a helper\'s context; only its length is recorded.', '']
    L += grid(['run id', 'question', 'run', 'replay worker model', 'role', 'inside', 'outside', 'generating models', 'helpers', 'helpers with index', 'index characters, min', 'max'],
              [[t['run_id'], t['question'], label(t), t['replay_worker_model'], t['replay_worker_role'], t['replay_worker_inside_list'], t['replay_worker_outside_list'], t['generating_models'], t['helpers'],
                t['helpers_with_memory_index'], t['memory_index_chars_min'], t['memory_index_chars_max']] for t in some])
    L += ['## Counts after merging', '', 'families: families of the last merge level. closing line: unique solutions in the run\'s own closing line. offered: solution ids listed for the choice of solutions to research.', '']
    L += grid(['run id', 'question', 'run', 'raw ideas', 'raw ideas, closing line', 'families', 'closing line', 'offered'],
              [[t['run_id'], t['question'], label(t), t['raw_ideas'], t['raw_ideas_closing_line'], t['families_final_level'], t['closing_line_unique_solutions'], t['ids_offered_for_selection']] for t in some])
    write_text(os.path.join(out, 'eligibility.md'), '\n'.join(L))
    for t in table:
        print('%s %-5s a%s %-26s %-9s %-3s %s%s' % (t['question'], label(t), t['attempt'], t['run_id'], t['selected'], t['eligible'], t.get('reasons') or '', ' | FLAG ' + t['flags'] if t.get('flags') else ''))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
