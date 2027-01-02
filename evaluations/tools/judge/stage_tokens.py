"""Output tokens of a run by stage, read from the local session transcripts.

usage: python -I stage_tokens.py <session dir> <collected run dir> <out.json>

The tokens a worker writes up to and including a submit call are given to the orders in that
call, in proportion to the length of each answer. Tokens after a worker's last submission and
the leading session's tokens are reported apart. Only numbers are written.
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa

REDEFINE = ('문제 재정의', '읽는 사람이 찾을 것')
ANALYSIS = ('자원과 범위 분석', '분석할 범위 고르기', '문제 확장 분석')


def messages(path):
    """[(message id, output tokens, [submit answers text])] in order, each message once."""
    got = collections.OrderedDict()
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get('message') or {}
            if r.get('type') != 'assistant':
                continue
            e = got.setdefault(m.get('id') or 'row%d' % n, [0, {}])
            e[0] = max(e[0], (m.get('usage') or {}).get('output_tokens') or 0)
            for b in m.get('content') if isinstance(m.get('content'), list) else []:
                if b.get('type') == 'tool_use' and (b.get('name') or '').endswith('triz_submit'):
                    a = (b.get('input') or {}).get('answers') or ''
                    e[1][b.get('id')] = a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)
    return [(v[0], list(v[1].values())) for v in got.values()]


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    session, folder, out = sys.argv[1:]
    run = Run(folder)
    stages, after = collections.Counter(), 0
    for p in glob.glob(os.path.join(glob.escape(session), 'subagents', '*.jsonl')):
        pending = 0
        for tokens, submits in messages(p):
            pending += tokens
            marks = []
            for s in submits:
                at = [(m.start(), m.group(1)) for m in re.finditer(r'"([A-Za-z][\w-]*~\w+)"\s*:', s) if m.group(1) in run.stage]
                ends = [x for x, _ in at[1:]] + [len(s)]
                marks += [(o, e - x) for (x, o), e in zip(at, ends)]
            if marks:
                total = sum(n for _, n in marks)
                for o, n in marks:
                    stages[run.stage[o]] += pending * n / total
                pending = 0
        after += pending
    lead = sum(t for t, _ in messages(os.path.join(session, 'main.jsonl')))
    work = sum(stages.values())
    res = {'question': run.question, 'run': run.label, 'whole_run': round(work + after + lead), 'lead': lead,
           'after_last_submission': after, 'stages': {k: round(v) for k, v in stages.most_common()},
           'without_redefinition': round(work - sum(stages[s] for s in REDEFINE)),
           'without_redefinition_and_analysis': round(work - sum(stages[s] for s in REDEFINE + ANALYSIS)),
           'run_json_total': run.info.get('output_tokens_total')}
    write_json(out, res)
    print('%s %s: whole run %d (run.json %s), after redefinition %d, after analysis %d' % (
        run.question, run.label, res['whole_run'], res['run_json_total'], res['without_redefinition'], res['without_redefinition_and_analysis']))


if __name__ == '__main__':
    main()
