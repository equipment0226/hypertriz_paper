"""Check from the session records that every judge kept to its one batch.

usage: python -I audit_judges.py <snapshot folder of one leader session> <tasks.tsv> <out.csv>
           [--model claude-sonnet-5-6] [--agent-type ma-judge-s56]

The snapshot holds main.jsonl (the leader) and subagents/agent-*.jsonl (the judges). The task
list has a heading line and three columns: batch id, batch file, verdict file. Every call counts,
also one that was refused or failed. Relative file paths cannot be resolved and are flagged.
SubagentHandback, the app's own call that returns a judge's last line to the leader, is allowed;
the length of what it returned is given, so that a judge that reported more than a line shows.
<out.csv> gets one line per judge and one for the leader; file names are written without folders.
Prints three summary lines. Exit code 1 when anything is flagged, 2 when there is nothing to audit
or a record is missing: no task, no judge, no leader, a batch given to nobody, a judge not finished. No batch or verdict content is
printed or written.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import read_json, write_csv

HANDBACK = 'SubagentHandback'
COLUMNS = ['role', 'agent', 'batch', 'agent_type', 'models', 'tools', 'reads', 'writes', 'handback_chars', 'finished', 'flags']


def norm(p):
    p = re.sub(r'/+', '/', str(p or '').replace('\\', '/'))
    return re.sub(r'^/([a-zA-Z])/', r'\1:/', p).casefold()


def record(path):
    """Models, prompt, calls [(tool, input)] and last stop reason of one transcript."""
    models, calls, prompt, stop = collections.Counter(), collections.OrderedDict(), None, None
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except ValueError:
                continue  # a snapshot of a running session can end inside a line
            m = r.get('message') or {}
            c = m.get('content')
            if r.get('type') == 'user' and prompt is None:
                prompt = c if isinstance(c, str) else '\n'.join(b.get('text', '') for b in c or [] if isinstance(b, dict))
            if r.get('type') != 'assistant':
                continue
            if m.get('model') and m['model'] != '<synthetic>':  # the app's own notices, no model answered
                models[m['model']] += 1
            stop = m.get('stop_reason') or stop
            for b in c if isinstance(c, list) else []:
                if b.get('type') in ('tool_use', 'server_tool_use', 'mcp_tool_use'):
                    calls[b.get('id') or 'row%d' % n] = (b.get('name') or '', b.get('input') or {})
    return models, prompt or '', list(calls.values()), stop


def retry(p):
    return re.sub(r'\.json$', '.retry1.json', p)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('snapshot')
    ap.add_argument('tasks')
    ap.add_argument('out')
    ap.add_argument('--model', default='claude-sonnet-5-6')
    ap.add_argument('--agent-type')
    a = ap.parse_args()
    with open(a.tasks, encoding='utf-8-sig') as f:
        tasks = [[x.strip() for x in line.split('\t')] for line in f if line.strip()][1:]
    tasks = {b: (norm(src), norm(dst)) for b, src, dst in tasks}
    if not tasks or not os.path.isfile(os.path.join(a.snapshot, 'main.jsonl')):
        print('NOTHING AUDITED: %s' % ('the task list is empty' if not tasks else 'no record of the leading session'))
        sys.exit(2)
    rows, given = [], collections.Counter()

    for p in sorted(glob.glob(os.path.join(glob.escape(a.snapshot), 'subagents', '*.jsonl'))):
        models, prompt, calls, stop = record(p)
        meta = p[:-6] + '.meta.json'
        kind = (read_json(meta).get('agentType') or '') if os.path.exists(meta) else ''
        text, flags = norm(prompt), []
        mine = [b for b, (src, _) in tasks.items() if re.search(re.escape(src) + r'(?![\w.])', text)]
        reads = [norm(i.get('file_path')) for n, i in calls if n == 'Read']
        writes = [norm(i.get('file_path')) for n, i in calls if n == 'Write']
        other = sorted({n for n, _ in calls} - {'Read', 'Write', HANDBACK})
        done = stop == 'end_turn' or any(n == HANDBACK for n, _ in calls)
        if len(mine) != 1:
            flags.append('prompt names %d batches of the list' % len(mine))
        else:
            src, dst = tasks[mine[0]]
            given[mine[0]] += 1
            # the second turn of the contrast experiment writes to <verdict>.retry1.json
            target = retry(dst) if re.search(re.escape(retry(dst)) + r'(?![\w.])', text) else dst
            if target not in text:
                flags.append('prompt does not name the verdict file')
            if set(reads) - {src}:
                flags.append('read another file')
            if set(writes) - {target}:
                flags.append('wrote another file')
            if done and src not in reads:
                flags.append('batch file not read')
            if done and target not in writes:
                flags.append('verdict file not written')
        if other:
            flags.append('other tool: ' + ' '.join(other))
        if set(models) - {a.model} or (done and not models):
            flags.append('model')
        if a.agent_type and kind != a.agent_type:
            flags.append('agent type')
        rows.append({'role': 'judge', 'agent': os.path.basename(p)[:-6], 'batch': ' '.join(mine), 'agent_type': kind, 'models': ' '.join(sorted(models)),
                     'tools': ' '.join('%s:%d' % x for x in sorted(collections.Counter(n for n, _ in calls).items())),
                     'reads': ' '.join(sorted({os.path.basename(x) for x in reads})), 'writes': ' '.join(os.path.basename(x) for x in writes),
                     'handback_chars': sum(len(str(i.get('message') or '')) for n, i in calls if n == HANDBACK), 'finished': int(done), 'flags': '; '.join(flags)})

    models, _, calls, stop = record(os.path.join(a.snapshot, 'main.jsonl'))
    files = {x for t in tasks.values() for x in t + (retry(t[1]),)}
    folders = {os.path.dirname(x) for x in files}
    flags, opened, unclear = [], set(), []
    own = re.compile(re.escape(os.path.dirname(norm(os.path.abspath(a.tasks)))) + r'/leader_\w+\.txt')
    for n, i in calls:
        if n in ('Agent', 'Task'):  # naming the two paths to a judge is the leader's job
            if i.get('model') or (a.agent_type and i.get('subagent_type') != a.agent_type):
                flags.append('a judge started with another type or model')
            continue
        strings = [norm(v) for v in i.values() if isinstance(v, str)]
        hit = [x for x in files if any(x in s for s in strings)] or [x for x in folders if any(x in s for s in strings)]
        if hit:
            opened.update(os.path.basename(x) for x in hit)
        elif n in ('Bash', 'PowerShell'):
            # one plain run of the checking script; anything joined to it has to be looked at
            if not re.fullmatch(r'\s*python\d?(\.exe)?\s+-I\s+("[^"]*check_verdicts\.py"|\S*check_verdicts\.py)(\s+("[^"$`]*"|[^\s;&|<>$`"]+))*\s*', str(i.get('command'))):
                unclear.append(n)
        elif n in ('Read', 'Grep', 'Glob', 'Write', 'Edit'):
            x = norm(i.get('file_path') or i.get('path'))
            if x != norm(os.path.abspath(a.tasks)) and not (n == 'Read' and own.fullmatch(x)):
                unclear.append('%s %s' % (n, os.path.basename(x)))
    if opened:
        flags.append('named batch or verdict files or folders outside a judge prompt: ' + ' '.join(sorted(opened)[:5]))
    if unclear:
        flags.append('to look at: ' + ', '.join(unclear))
    if set(models) - {a.model}:
        flags.append('model')
    flags = list(dict.fromkeys(flags))
    rows.append({'role': 'leader', 'agent': 'main', 'models': ' '.join(sorted(models)), 'finished': int(stop == 'end_turn'),
                 'tools': ' '.join('%s:%d' % x for x in sorted(collections.Counter(n for n, _ in calls).items())), 'flags': '; '.join(flags)})
    write_csv(a.out, rows, COLUMNS)
    judges = rows[:-1]
    bad = [r for r in judges if r['flags']]
    clean = [r for r in judges if not r['flags'] and r['finished']]
    print('judges %d: clean %d, flagged %d, not finished and not flagged %d' % (len(judges), len(clean), len(bad), len(judges) - len(clean) - len(bad)))
    print('batches of the list %d: given once %d, given more than once %d, not given %d' % (
        len(tasks), sum(v == 1 for v in given.values()), sum(v > 1 for v in given.values()), len(tasks) - len(given)))
    print('leader: read a batch or verdict file: %s; flags: %s' % ('possibly, see the CSV' if opened else 'none found', '; '.join(flags) or 'none'))
    lost = []
    if not judges:
        lost.append('no record of any judge')
    if len(tasks) > len(given):
        lost.append('%d batches without a judge' % (len(tasks) - len(given)))
    if any(not r['finished'] for r in judges):
        lost.append('%d judges not finished' % sum(not r['finished'] for r in judges))
    if lost:
        print('NOT COMPLETE: ' + '; '.join(lost))
    sys.exit(2 if lost else 1 if bad or flags else 0)


if __name__ == '__main__':
    main()
