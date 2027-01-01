"""One command from the collected runs to judging tasks. Run it again whenever runs finish.

usage: python -I build_all.py <settings.json> [--partial] [--accept-missing] [--only Q-004,Q-001]

settings.json (paths relative to that file, or absolute):
  registry   lines "name|session id|question|condition|repeat|replay file"
  sessions   folder with one session snapshot per registry name
  collected  folder with <question>_<condition>[_r2]/ of eval_collect.py
  inputs     folder with <question>_input.json, without the hyphen in the name
  baseline   output folder of verify_baseline.py
  out        folder to write
  prompts    optional folder of JUDGE_PROMPT.md and GROUP_PROMPT.md
  agent      name of the judging agent definition
  questions  planned questions in order, for the empty tables
  exclusions optional exclusion list, used by the analysis

A run counts as complete when its run.json says looks_complete. A question is turned into
batches when A, A_r2, B, C, D and the single-call answer are all there, because all its
solutions are mixed in one shuffle; --partial builds with what there is, for a dry run only.
Batches that exist are kept while their sources are the same, replaced while no reply exists,
and never replaced once a reply exists. Writes manifest.json, batch_manifest.csv,
round<N>_tasks.tsv, leader_round<N>.txt, group_tasks.tsv, leader_group.txt and, when every
grouping reply is there, analysis/.
"""
import argparse
import hashlib
import os
import subprocess
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge_lib import *  # noqa
from check_verdicts import state

NEEDED = RUN_ORDER
LEADER = """너는 심사 작업을 나눠 맡기는 진행자다. 판정은 하지 않는다.

작업 목록: {tasks}
목록의 열: batch(묶음 번호), file(묶음 파일), reply(답을 쓸 파일). 모두 {n}줄이다.

할 일
1. 아래 명령으로 남은 작업을 본다. 출력의 열은 상태, 묶음 번호, 묶음 파일, 답을 쓸 파일이다.
   python -I "{check}" "{tasks}"
2. open인 줄을 열 개씩 맡긴다. 한 줄에 {agent} 에이전트 하나를 띄우고, 모델은 따로 정하지 않는다. 지시문은 아래 두 줄만 쓴다.
   묶음 파일: <묶음 파일>
   답을 쓸 파일: <답을 쓸 파일>
3. 열 개가 모두 끝나면 1의 명령을 다시 돌리고 남은 줄을 맡긴다. open이 0이 될 때까지 되풀이한다.
   답이 없거나 형식이 틀린 묶음은 명령이 다시 open으로 내고 쓸 파일 이름을 바꿔 준다. 한 묶음을 모두 두 번까지만 맡긴다. 두 번째에도 답 파일이 생기지 않으면 그 묶음 번호를 적고 넘어간다.
4. 끝나면 마지막 줄의 수(done, open, given up, all)와 넘어간 묶음 번호만 한 줄로 적는다.

지킬 것
- 묶음 파일과 답 파일을 열어 보지 않는다. 내용을 묻거나 옮겨 적지 않는다.
- 답 파일을 고치거나 지우지 않는다.
- 에이전트의 지시문에 위 두 줄 말고 다른 말을 넣지 않는다.
"""


def tool(name, *args, ok=(0,)):
    p = subprocess.run([sys.executable, '-I', os.path.join(HERE, name)] + [str(x) for x in args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if p.returncode not in ok:
        sys.exit('%s ended with %d\n%s\n%s' % (name, p.returncode, p.stdout, p.stderr))
    return p.returncode, (p.stdout.strip().split('\n') or [''])


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def task_files(out, name, leader, rows, agent):
    """rows: (batch id, batch file, reply file)"""
    p = out + '/' + name
    write_text(p, 'batch\tfile\treply\n' + ''.join('\t'.join(r) + '\n' for r in rows))
    write_text(os.path.join(out, leader), LEADER.format(tasks=p, n=len(rows), check=os.path.join(HERE, 'check_verdicts.py').replace('\\', '/'), agent=agent))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('settings')
    ap.add_argument('--partial', action='store_true')
    ap.add_argument('--accept-missing', action='store_true', help='go on although some batches were given out twice without a readable reply')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    cfg = read_json(a.settings)
    at = lambda x: os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(a.settings)), x)).replace('\\', '/')
    out, collected = at(cfg['out']) + ('_partial' if a.partial else ''), at(cfg['collected'])
    man, seen, only = {'questions': {}, 'baseline_answers': at(os.path.join(cfg['baseline'], 'answers.csv'))}, {}, [x for x in a.only.split(',') if x]
    with open(at(cfg['registry']), encoding='utf-8') as f:
        lines = [x.strip().split('|') for x in f if x.strip() and not x.startswith('#')]
    for name, _, q, cond, rep, *_ in lines:
        label = cond + ('_r' + rep if rep and rep != '1' else '')
        folder = '%s/%s_%s' % (collected, q, label)
        if only and q not in only:
            continue
        seen.setdefault(q, {})[label] = 0
        if not os.path.exists(folder + '/run.json') or not read_json(folder + '/run.json').get('looks_complete'):
            continue
        refs, sol, tok = ('%s/%s/%s_%s.%s' % (out, d, q, label, e) for d, e in (('refs', 'json'), ('solutions', 'jsonl'), ('tokens', 'json')))
        for p in (refs, sol, tok):
            os.makedirs(os.path.dirname(p), exist_ok=True)
        session = at(cfg['sessions']) + '/' + name
        tool('build_refs.py', session, folder, refs)
        tool('extract_solutions.py', folder, sol, '--refs', refs)
        tool('stage_tokens.py', session, folder, tok)
        seen[q][label] = 1
        e = man['questions'].setdefault(q, {'input': at('%s/%s_input.json' % (cfg['inputs'], q.replace('-', ''))), 'solutions': {}, 'runs': {}, 'tokens': {}})
        e['solutions'][label], e['runs'][label], e['tokens'][label] = sol, folder, tok
    for q, e in man['questions'].items():
        p = at('%s/solutions/%s_BASE.jsonl' % (cfg['baseline'], q))
        if os.path.exists(p):
            e['solutions']['BASE'] = p
    mpath = out + '/manifest.json'
    write_json(mpath, man)

    prompts = ['--prompts', at(cfg['prompts'])] if cfg.get('prompts') else []
    tasks, gtasks, rows, built = collections.defaultdict(list), [], [], []
    for q in seen:
        have = man['questions'].get(q, {}).get('solutions', {})
        lack = [x for x in NEEDED if x not in have]
        if not have or (lack and not a.partial):
            print('%s: waits for %s' % (q, ', '.join(lack)))
            continue
        work = '%s/work/%s' % (out, q)
        bpath = os.path.join(work, 'private', 'batches.json')
        replies = os.path.isdir(work + '/verdicts') and os.listdir(work + '/verdicts')
        old = read_json(bpath) if os.path.exists(bpath) else None
        want = {k: sha(p) for k, p in have.items()}
        prompt_sha = hashlib.sha256(prompt_text('JUDGE_PROMPT.md', at(cfg['prompts']) if cfg.get('prompts') else None).encode()).hexdigest()
        same = old and old['source_sha256'] == want and old['prompt_sha256'] == prompt_sha
        if old and not same and replies:
            print('%s: NOT REBUILT, replies exist but the solutions or the prompt changed since the batches were made' % q)
        elif not same:
            print(tool('make_batches.py', mpath, q, work, '--force', *prompts)[1][-1])
        else:
            print('%s: batches unchanged' % q)
        os.makedirs(work + '/verdicts', exist_ok=True)
        os.makedirs(work + '/groups', exist_ok=True)
        plan = read_json(bpath)
        states = []
        for b in plan['batches']:
            src, dst = '%s/judge/%s.md' % (work, b['batch']), '%s/verdicts/%s.json' % (work, b['batch'])
            tasks[b['round']].append((b['batch'], src, dst))
            states.append(state(b['batch'], src, dst)[0])
            rows.append({'kind': 'judge', 'question': q, 'round': b['round'], 'batch': b['batch'], 'items': len(b['keys']), 'seed': b['seed'],
                         'prompt_sha256': plan['prompt_sha256'], 'batch_sha256': b['sha256'], 'file_unchanged': int(sha(src) == b['sha256'])})
        if 'open' not in states or a.accept_missing:  # every batch is answered, or was asked twice
            print(tool('merge_verdicts.py', mpath, q, work, *prompts, *(['--accept-missing'] if set(states) != {'done'} else []))[1][0])
            groups = read_json(os.path.join(work, 'private', 'group_batches.json'))
            for g in groups['batches']:
                src, dst = '%s/group/%s.md' % (work, g['batch']), '%s/groups/%s.json' % (work, g['batch'])
                gtasks.append((g['batch'], src, dst))
                rows.append({'kind': 'group', 'question': q, 'round': g['round'], 'batch': g['batch'], 'items': len(g['keys']), 'seed': g['seed'],
                             'prompt_sha256': groups['prompt_sha256'], 'batch_sha256': g['sha256'], 'file_unchanged': int(sha(src) == g['sha256'])})
            if all(state(g['batch'], '%s/group/%s.md' % (work, g['batch']), '%s/groups/%s.json' % (work, g['batch']))[0] != 'open' for g in groups['batches']):
                built.append(q)
    for r in sorted(tasks):
        task_files(out, 'round%d_tasks.tsv' % r, 'leader_round%d.txt' % r, tasks[r], cfg['agent'])
    if gtasks:
        task_files(out, 'group_tasks.tsv', 'leader_group.txt', gtasks, cfg['agent'])
    write_csv(out + '/batch_manifest.csv', rows, ['kind', 'question', 'round', 'batch', 'items', 'seed', 'prompt_sha256', 'batch_sha256', 'file_unchanged'])
    extra = ['--exclusions', at(cfg['exclusions'])] if cfg.get('exclusions') else []
    if built:
        print('analysis: ' + tool('analyze.py', mpath, out + '/work', out + '/analysis', '--layout-questions', ','.join(cfg['questions']), *extra)[1][-1])
    tool('latex_tables.py', out + '/tables/layout', *cfg['questions'])
    print('batches: ' + (', '.join('round %d: %d' % (r, len(t)) for r, t in sorted(tasks.items())) or 'none') + '; grouping: %d' % len(gtasks))


if __name__ == '__main__':
    main()
