"""Gate after the replay worker, called by replay_gate.sh.

usage: replay_gate.py <replay agent> <question> <condition> <repeat or -> <replay json> <run id>

Finds the leading session by the run id its solve call got back (not by a worker name, which a
second attempt shares), copies the record into sessions/<run folder>/, collects it into
collected_gate/<run folder>/ and passes only when
  - the list equals the one its source runs call for, and the source runs fit the arm,
  - every listed answer is in the run once, identical, and nothing else was submitted, in any outcome,
  - question, constraints, settings, models by role and tools are right, and one run id was used.
<run folder> = <question>_<condition>_r<repeat>_a<attempt>_<run id>. A second call for the same run
refreshes its own folder; another run never shares it. On a pass the run is added to registry.txt.

Folders: GATE_SCRATCH (holds eval/), GATE_WORK (relative paths of replay lists start here),
GATE_PROJECT (session records). Defaults: the folder above the tools; the current folder; and the
project folder of the client that belongs to GATE_WORK.
"""
import csv
import glob
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eval_collect as E
import make_replay as M

ARMS = {('A', 2): 'a', ('B', 1): 'b', ('C', 1): 'c', ('D', 1): 'd'}


def fail(code, text):
    print('GATE FAIL ' + text)
    sys.exit(code)


def leading_sessions(project, run_id):
    """Session records whose own solve call was answered with this run id."""
    found = []
    for p in sorted(glob.glob(os.path.join(glob.escape(project), '*.jsonl'))):
        with open(p, encoding='utf-8', errors='replace') as f:
            if not any(run_id in line for line in f):
                continue
        solves = [c for c in E.read_session(p)['calls'] if c['name'].endswith('triz_solve')]
        if any(E.call_run(c) == run_id for c in solves):
            found.append(p)
    return found


def snapshot(session, dest):
    tmp = dest + '.new'
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(os.path.join(tmp, 'subagents'))
    shutil.copy2(session, os.path.join(tmp, 'main.jsonl'))
    for p in glob.glob(os.path.join(glob.escape(session[:-6]), 'subagents', 'agent-*')):
        if p.endswith(('.jsonl', '.meta.json')):
            shutil.copy2(p, os.path.join(tmp, 'subagents'))
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(tmp, dest)


def collected_run(root, run_id):
    for p in glob.glob(os.path.join(glob.escape(root), '*', 'run.json')):
        with open(p, encoding='utf-8') as f:
            if json.load(f).get('run_id') == run_id:
                return os.path.dirname(p)
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 7:
        fail(2, 'usage: agent, question, condition, repeat or -, replay json, run id')
    agent, q, cond, rep, replay, run_id = sys.argv[1:]
    rep = 1 if rep == '-' else int(rep) if rep.isdigit() else 0
    if (cond, rep) not in ARMS or not re.fullmatch(r'Q-\d{3}', q) or not E.RUN_ID.fullmatch(run_id) or not re.fullmatch(r'triz-replay-[a-z0-9-]+', agent):
        fail(2, 'usage: bad agent, question, condition, repeat or run id')
    scratch = os.environ.get('GATE_SCRATCH') or os.path.dirname(HERE)
    work = os.environ.get('GATE_WORK') or os.getcwd()
    project = os.environ.get('GATE_PROJECT') or os.path.join(os.path.expanduser('~'), '.claude', 'projects', re.sub(r'[^A-Za-z0-9]', '-', work))
    path, ev = os.path.join(work, replay), os.path.join(scratch, 'eval')
    if not os.path.isfile(path):
        fail(2, 'replay list not found')
    hits = leading_sessions(project, run_id)
    if len(hits) != 1:
        fail(3, 'session record %s' % ('not found' if not hits else 'not unique (%d)' % len(hits)))

    registry = os.path.join(ev, 'registry.txt')
    lines = []
    if os.path.exists(registry):
        with open(registry, encoding='utf-8') as f:
            lines = [x.rstrip('\n').split('|') for x in f if x.strip()]
    gate_root = os.path.join(ev, 'collected_gate')
    own = '%s_%s_r%d_a' % (q, cond, rep)
    old = [os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(gate_root), own + '*'))]
    mine = [x for x in old if x.endswith('_' + run_id)]
    attempt = int(re.match(re.escape(own) + r'(\d+)_', mine[0]).group(1)) if mine else 1 + max([int(m.group(1)) for x in old if (m := re.match(re.escape(own) + r'(\d+)_', x))] or [0])
    name = '%s%d_%s' % (own, attempt, run_id)
    snapshot(hits[0], os.path.join(ev, 'sessions', name))
    inp = os.path.join(ev, q.replace('-', '') + '_input.json')
    run, _, comp = E.collect(os.path.join(ev, 'sessions', name), os.path.join(gate_root, name), q, cond, rep,
                             input_file=inp if os.path.isfile(inp) else None, replay_file=path, attempt=attempt, replay_agent=agent)
    bad = []
    if run['run_id'] != run_id:
        bad.append('the session is run %s' % run['run_id'])

    # the list itself, against its source runs
    ref, arm = E.read_replay(path), ARMS[(cond, rep)]
    roots = [x for x in (os.environ.get('GATE_COLLECTED'), os.path.join(ev, 'collected3')) if x]
    find = lambda r: next((d for root in roots for d in [collected_run(root, r)] if d), None) if r else None
    src = find(ref.get('source_run'))
    base = src if arm != 'd' else find(ref.get('base_run')) or find(next((e.get('source_run') for e in ref.get('entries') or [] if e.get('stage') == M.READER), None))
    if not src or not base:
        bad.append('source run of the list is not among the collected runs')
    else:
        a, b = M.load(src), M.load(base)
        bad += M.check_source(arm, ref.get('kind'), a, b)
        if ref.get('question') != q or a['run'].get('question') != q:
            bad.append('the list is for %s' % ref.get('question'))
        try:
            bad += M.compare_list(ref, M.expected_entries(M.KIND_OF_ARM[arm][0], a, b, M.env_names('REPLAY_ALLOW_INSIDE') + (ref.get('allow_inside') or []),
                                                          M.env_names('REPLAY_KEEP_SOLE') + (ref.get('keep_sole') or []))[0])
        except M.Refused as e:
            bad.append(str(e))

    # the run so far
    r = comp['replay']
    if r['verdict'] != 'pass':
        bad.append('%d/%d identical, differing: %s' % (r['identical'], r['compared'], ' '.join(str(x['label']) for x in r['entries'] if not x['identical'])))
    listed = {(e.get('stage'), e.get('label')) for e in ref.get('entries') or []}
    with open(os.path.join(gate_root, name, 'answers_history.csv'), encoding='utf-8-sig', newline='') as f:
        hist = list(csv.DictReader(f))
    beyond = sorted({x['order_id'] for x in hist if (x['stage'], x['order_id'].split('~')[0]) not in listed})
    if beyond:
        bad.append('submitted beyond the list, in any outcome: %d orders' % len(beyond))
    loose = [x['order_id'] for x in hist if x['outcome'] not in ('accepted', 'returned', 'not_used')]
    if loose:
        bad.append('%d submissions neither accepted nor returned' % len(loose))
    if run['helper_count'] != 1:
        bad.append('%d helpers, expected 1' % run['helper_count'])
    for k in ('input', 'settings', 'models', 'helper_tools'):
        if comp[k]['verdict'] != 'pass':
            bad.append('%s: %s' % (k, '; '.join(comp[k].get('problems') or [comp[k]['verdict']])))
    if run['other_runs']:
        bad.append('calls of another run')
    with open(os.path.join(gate_root, name, 'gate.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'run_id': run_id, 'pass': not bad, 'problems': bad}, f, ensure_ascii=False, indent=1)
    if bad:
        fail(1, '; '.join(bad))
    sid = os.path.basename(hits[0])[:-6]
    if not any(len(x) > 1 and x[1] == sid for x in lines):
        with open(registry, 'a', encoding='utf-8', newline='\n') as f:
            f.write('|'.join([name, sid, q, cond, str(rep) if rep > 1 else '', replay, str(attempt), agent, run_id]) + '\n')
    print('GATE PASS %d/%d, nothing else submitted' % (r['identical'], r['compared']))


if __name__ == '__main__':
    main()
