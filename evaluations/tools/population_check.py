# population_check.py <repository root> <out folder>
# Two checks on the evaluation population (the 20 regular runs), both from files already in this repository.
# (1) Per run: how many solutions entered the review step and how many finished it, and how many calls were new
#     and how many were reused from an earlier run (Q-XXX/logs/run_terminal.json).
# (2) The totals the paper reports, with and without Q-001, the one regular run that reused calls of an earlier run
#     (evaluations/TRACK-COUNTS/per_question.csv, evaluations/SUMMARY-COVERAGE/summary_coverage_per_question.csv).
import csv
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
ROOT, OUT = sys.argv[1], sys.argv[2]
OUTSIDE = {'Q-018'}                   # design example of chapter 3, not in the evaluation population
REUSED = 'Q-001'                      # regular run that reused calls of an earlier run


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


os.makedirs(OUT, exist_ok=True)
runs = []
for p in sorted(glob.glob(os.path.join(ROOT, 'Q-*', 'logs', 'run_terminal.json'))):
    q = os.path.basename(os.path.dirname(os.path.dirname(p)))
    with open(p, encoding='utf-8') as f:
        a = json.load(f)['attributes']
    s, u = a['execution_summary'], a['agent_usage']
    runs.append({
        'question': q,
        'group': 'outside' if q in OUTSIDE else 'population',
        'research_success': s['successful_research_count'],
        'review_input': s['simulator_input_count'],
        'review_success': s['successful_simulation_count'],
        'review_completion_pct': '%.1f' % (100 * s['successful_simulation_count'] / s['simulator_input_count']),
        'calls_new': sum(v.get('calls', 0) for v in u.values()),
        'calls_reused': sum(v.get('reused', 0) for v in u.values()),
    })
write_csv(os.path.join(OUT, 'review_completion.csv'), runs)

track = {r['question']: r for r in read_csv(os.path.join(ROOT, 'evaluations', 'TRACK-COUNTS', 'per_question.csv'))}
cov = {r['question']: r for r in read_csv(os.path.join(ROOT, 'evaluations', 'SUMMARY-COVERAGE',
                                                     'summary_coverage_per_question.csv'))}
pop = [r['question'] for r in runs if r['group'] == 'population']


def totals(label, qs):
    t = {'set': label, 'questions': len(qs),
         'raw_ideas': sum(int(track[q]['raw_ideas']) for q in qs),
         'unique_after_merge': sum(int(track[q]['unique_after_merge']) for q in qs),
         'final_solutions': sum(int(cov[q]['candidates']) for q in qs),
         'adopted_references': sum(int(cov[q]['adopted']) for q in qs),
         'relaxed_matched': sum(int(cov[q]['full_relaxed']) for q in qs),
         'strict_matched': sum(int(cov[q]['full_strict']) for q in qs)}
    t['relaxed_pct'] = '%.1f' % (100 * t['relaxed_matched'] / t['adopted_references'])
    t['strict_pct'] = '%.1f' % (100 * t['strict_matched'] / t['adopted_references'])
    return t


sens = [totals('20 regular runs', pop), totals('without ' + REUSED, [q for q in pop if q != REUSED])]
write_csv(os.path.join(OUT, 'q001_sensitivity.csv'), sens)

rate = {r['question']: float(r['review_completion_pct']) for r in runs}
inside = [rate[q] for q in pop]
print('runs read: %d (population %d, outside %d)' % (len(runs), len(pop), len(runs) - len(pop)))
print('review completion in the population: min %.1f, max %.1f, all reviewed %d of %d'
      % (min(inside), max(inside), sum(r['review_success'] for r in runs if r['group'] == 'population'),
         sum(r['review_input'] for r in runs if r['group'] == 'population')))
for r in runs:
    if r['group'] == 'outside' or r['calls_reused']:
        print('%s: review %d of %d (%s%%), calls new %d, reused %d'
              % (r['question'], r['review_success'], r['review_input'], r['review_completion_pct'],
                 r['calls_new'], r['calls_reused']))
print('population calls: new %d, reused %d, sum %d'
      % (sum(r['calls_new'] for r in runs if r['group'] == 'population'),
         sum(r['calls_reused'] for r in runs if r['group'] == 'population'),
         sum(r['calls_new'] + r['calls_reused'] for r in runs if r['group'] == 'population')))
for t in sens:
    print('%s: raw ideas %d, unique %d, final %d, adopted %d, relaxed %d (%s%%), strict %d (%s%%)'
          % (t['set'], t['raw_ideas'], t['unique_after_merge'], t['final_solutions'], t['adopted_references'],
             t['relaxed_matched'], t['relaxed_pct'], t['strict_matched'], t['strict_pct']))
