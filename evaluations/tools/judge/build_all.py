"""One command from the collected runs to judging tasks. Run it again whenever runs finish.

usage: python -I build_all.py <settings.json> [--accept-missing] [--only Q-004,Q-001]

settings.json (paths relative to that file, or absolute):
  attempts    table of every attempt (ab_attempts.tsv): names the session snapshot of a run
  eligibility eligibility.csv of eval_eligibility.py: only selected runs with "yes" are used
  sessions    folder with one session snapshot per attempt name
  collected   folder with one <question>_<condition>_r<n>_a<n>_<run id>/ per attempt
  inputs      folder with <question>_input.json, without the hyphen in the name
  baseline    output folder of verify_baseline.py, with verification.csv
  out         folder to write
  prompts     folder of JUDGE_PROMPT.md and GROUP_PROMPT.md
  agent       name of the judging agent definition
  questions   planned questions in order
  sources     question -> the sources it is judged with, out of A, A_r2, B, C, D, BASE
  optional    sources a question can do without (A_r2): left out when never started or not eligible;
              one that is still running is waited for, because adding it later voids the verdicts
  exclusions  the exceptions bound to run ids, used by the analysis
  accept_unresolved  true lets a question through although raw ideas could not be traced (default false)

A question is held, with the reason, until every other source of its list is eligible; all its
solutions are mixed in one shuffle, so a part is never built. Everything a question's batches rest on
is copied to work/<question>/v<n>/inputs and locked by hash (private/lock.json). The same inputs keep
their version. Changed inputs make v<n+1>; earlier versions, with their replies, stay as they are.
Exit code 3 when a locked file was changed, 0 otherwise. Writes manifest.json, held.csv,
coverage.csv, batch_manifest.csv, round<N>_tasks.tsv, leader_round<N>.txt, group_tasks.tsv,
leader_group.txt and, once three grouping rounds of a question are complete, analysis_<versions>/.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge_lib import *  # noqa
from check_verdicts import state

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


def ready(q, cfg, at, table, attempts):
    """(sources to use, why the question is held, notes)"""
    use, held, notes = [], [], []
    for label in (cfg['sources'].get(q) or []):
        if label not in RUN_ORDER:
            sys.exit('%s: unknown source %s' % (q, label))
        cond, rep = (label.split('_r') + ['1'])[:2]
        mine = [t for t in table if t['question'] == q and t['condition'] == cond and t['repeat'] == rep and t['selected'] == 'selected']
        if len(mine) > 1:
            sys.exit('%s %s: two selected attempts' % (q, label))
        t = mine[0] if mine else None
        if t and t['eligible'] == 'yes':
            use.append(label)
        elif label in (cfg.get('optional') or []) and not (t and t.get('run_id') and t.get('server_completion_response') == 'no'):
            notes.append('%s left out: %s' % (label, t['reasons'] if t else 'not run'))
        else:
            held.append('%s: %s' % (label, 'not run' if not t else t['reasons'] or 'not eligible'))
    for label in ('A', 'B', 'C', 'D', 'BASE'):
        if label not in (cfg['sources'].get(q) or []):
            held.append(label + ': not in the settings')
    return use, held, notes


def extract(q, label, cfg, at, attempts, table, out):
    """Solutions, references and tokens of one run, in extracted/<run id>/."""
    cond, rep = (label.split('_r') + ['1'])[:2]
    t = next(t for t in table if t['question'] == q and t['condition'] == cond and t['repeat'] == rep and t['selected'] == 'selected')
    name = next(r['name'] for r in attempts if (r['question'], r['condition'], r['repeat'], r['attempt']) == (q, cond, rep, t['attempt']))
    folder = '%s/%s_%s_r%s_a%s_%s' % (at(cfg['collected']), q, cond, rep, t['attempt'], t['run_id'])
    if read_json(folder + '/run.json')['run_id'] != t['run_id']:
        sys.exit('%s %s: the collected folder holds another run' % (q, label))
    d = '%s/extracted/%s' % (out, t['run_id'])
    session = at(cfg['sessions']) + '/' + name
    tool('build_refs.py', session, folder, d + '/refs.json')
    tool('extract_solutions.py', folder, d + '/solutions.jsonl', '--refs', d + '/refs.json')
    tool('stage_tokens.py', session, folder, d + '/tokens.json')
    for x in ('run.json', 'compliance.json'):
        shutil.copyfile(folder + '/' + x, d + '/' + x)
    return d


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('settings')
    ap.add_argument('--accept-missing', action='store_true', help='go on although some batches were given out twice without a valid reply')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    cfg = read_json(a.settings)
    at = lambda x: os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(a.settings)), x)).replace('\\', '/')
    out, only = at(cfg['out']), [x for x in a.only.split(',') if x]
    table = read_csv(at(cfg['eligibility']))
    with open(at(cfg['attempts']), encoding='utf-8') as f:
        rows = [x.rstrip('\r\n').split('\t') for x in f if x.strip()]
    attempts = [dict(zip(rows[0], r)) for r in rows[1:]]
    base = at(cfg['baseline'])
    prompts = {n: prompt_text(n, at(cfg['prompts'])) for n in ('JUDGE_PROMPT.md', 'GROUP_PROMPT.md')}
    man = {'questions': {}, 'held': {}, 'notes': {}}
    tasks, gtasks, rows, built, cover = collections.defaultdict(list), [], [], [], []
    stopped = []
    for q in cfg['questions']:
        if only and q not in only:
            continue
        use, held, notes = ready(q, cfg, at, table, attempts)
        if 'BASE' in use:
            why = base_state(verification(base), q, '%s/solutions/%s_BASE.jsonl' % (base, q))
            if why:
                held.append('BASE: ' + why)
        if held:
            man['held'][q] = '; '.join(held)
            print('%s: held, %s' % (q, man['held'][q]))
            continue
        src = {}  # name inside inputs/ -> file now
        src['question.json'] = at('%s/%s_input.json' % (cfg['inputs'], q.replace('-', '')))
        for label in use:
            if label == 'BASE':
                src['BASE/solutions.jsonl'] = '%s/solutions/%s_BASE.jsonl' % (base, q)
                src['BASE/verification.csv'] = base + '/verification.csv'
                continue
            d = extract(q, label, cfg, at, attempts, table, out)
            s = read_json(d + '/solutions.jsonl.summary.json')
            cover.append({'question': q, 'run': label, 'raw_ideas': s['raw_ideas'], 'solutions': s['solutions'], **s.get('coverage', {}), 'unmatched_entries': len(s.get('unresolved_entries', [])),
                          'families_lost': s.get('families_lost', ''), 'resolved': int(bool(s.get('resolved'))), 'ids_listed_by_server': s.get('checks', {}).get('unique_ids_listed_by_server', ''),
                          'same_idea_count': s.get('checks', {}).get('raw_idea_count_matching', ''), 'notes': '; '.join(s['notes'])})
            if not s.get('resolved'):
                (notes if cfg.get('accept_unresolved') else held).append('%s: raw ideas not traced to solutions, see coverage.csv' % label)
            for x in ('solutions.jsonl', 'solutions.jsonl.raw.jsonl', 'solutions.jsonl.coverage.csv', 'tokens.json', 'run.json', 'compliance.json'):
                src['%s/%s' % (label, x)] = d + '/' + x
        if held:
            man['held'][q] = '; '.join(held)
            print('%s: held, %s' % (q, man['held'][q]))
            continue
        want = {**{k: sha(p) for k, p in src.items()}, **{k: hashlib.sha256(t.encode()).hexdigest() for k, t in prompts.items()}}
        top = '%s/work/%s' % (out, q)
        made = sorted((int(x[1:]) for x in (os.listdir(top) if os.path.isdir(top) else []) if re.fullmatch(r'v\d+', x)))
        last = '%s/v%d' % (top, made[-1]) if made else None
        if last and read_json(last + '/inputs/sources.json') == want:
            work, n = last, made[-1]
            bad = check_lock(work)
            if bad:
                stopped.append(q)
                print('%s: STOPPED, v%d differs from its lock: %s' % (q, n, '; '.join(bad[:8])))
                man['held'][q] = 'locked files were changed'
                continue
            print('%s: v%d unchanged' % (q, n))
        else:
            n = made[-1] + 1 if made else 1
            work = '%s/v%d' % (top, n)
            for k, p in src.items():
                os.makedirs(os.path.dirname('%s/inputs/%s' % (work, k)), exist_ok=True)
                shutil.copyfile(p, '%s/inputs/%s' % (work, k))
            write_json(work + '/inputs/sources.json', want)
            runs = [x for x in use if x != 'BASE']
            write_json(work + '/manifest.json', {'questions': {q: {
                'input': 'inputs/question.json', 'sources': use, 'solutions': {x: 'inputs/%s/solutions.jsonl' % x for x in use}, 'runs': {x: 'inputs/' + x for x in runs},
                'tokens': {x: 'inputs/%s/tokens.json' % x for x in runs}, 'verification': 'inputs/BASE/verification.csv', 'locked': ['inputs/BASE/verification.csv', 'inputs/sources.json']}}})
            print('v%d %s' % (n, tool('make_batches.py', work + '/manifest.json', q, work, '--prompts', at(cfg['prompts']))[1][-1]))
            if last:
                print('%s: inputs changed (%s), v%d is kept and v%d starts without replies' % (
                    q, ', '.join(sorted(k for k in set(want) | set(read_json(last + '/inputs/sources.json')) if want.get(k) != read_json(last + '/inputs/sources.json').get(k))), made[-1], n))
        for x in ('verdicts', 'groups'):
            os.makedirs(work + '/' + x, exist_ok=True)
        man['questions'][q] = {'work': os.path.relpath(work, out).replace('\\', '/'), 'version': n, 'sources': use}
        man['notes'][q] = '; '.join(notes)
        plan = read_json(work + '/private/batches.json')
        states = []
        for b in plan['batches']:
            f, dst = '%s/judge/%s.md' % (work, b['batch']), '%s/verdicts/%s.json' % (work, b['batch'])
            tasks[b['round']].append((b['batch'], f, dst))
            states.append(state(b['batch'], f, dst)[0])
            rows.append({'kind': 'judge', 'question': q, 'version': n, 'round': b['round'], 'batch': b['batch'], 'items': len(b['keys']), 'seed': b['seed'],
                         'prompt_sha256': plan['prompt_sha256'], 'batch_sha256': b['sha256']})
        if 'open' not in states and (set(states) == {'done'} or a.accept_missing):
            print(tool('merge_verdicts.py', work + '/manifest.json', q, work, *(['--accept-missing'] if set(states) != {'done'} else []))[1][0])
            groups = read_json(work + '/private/group_batches.json')
            gs = []
            for g in groups['batches']:
                f, dst = '%s/group/%s.md' % (work, g['batch']), '%s/groups/%s.json' % (work, g['batch'])
                gtasks.append((g['batch'], f, dst))
                gs.append(state(g['batch'], f, dst)[0])
                rows.append({'kind': 'group', 'question': q, 'version': n, 'round': g['round'], 'batch': g['batch'], 'items': len(g['keys']), 'seed': g['seed'],
                             'prompt_sha256': groups['prompt_sha256'], 'batch_sha256': g['sha256']})
            if set(gs) <= {'done'}:
                built.append(q)
        elif 'open' not in states:
            print('%s: %d batches have no valid reply after the retry; --accept-missing goes on without them' % (q, states.count('given up')))
    write_json(out + '/manifest.json', man)
    write_csv(out + '/held.csv', [{'question': q, 'reason': w} for q, w in man['held'].items()], ['question', 'reason'])
    write_csv(out + '/coverage.csv', cover, ['question', 'run', 'raw_ideas', 'solutions', 'merged', 'not grouped', 'several', 'missing', 'excluded in grouping', 'unmatched_entries', 'families_lost', 'resolved',
                                             'ids_listed_by_server', 'same_idea_count', 'notes'])
    for r in sorted(tasks):
        task_files(out, 'round%d_tasks.tsv' % r, 'leader_round%d.txt' % r, tasks[r], cfg['agent'])
    if gtasks:
        task_files(out, 'group_tasks.tsv', 'leader_group.txt', gtasks, cfg['agent'])
    write_csv(out + '/batch_manifest.csv', rows, ['kind', 'question', 'version', 'round', 'batch', 'items', 'seed', 'prompt_sha256', 'batch_sha256'])
    extra = ['--exclusions', at(cfg['exclusions'])] if cfg.get('exclusions') else []
    if built and not stopped:
        folder = 'analysis_' + '_'.join('%sv%d' % (q.replace('-', ''), man['questions'][q]['version']) for q in built)
        print('%s: %s' % (folder, tool('analyze.py', out + '/manifest.json', out + '/work', out + '/' + folder, '--layout-questions', ','.join(cfg['questions']), *extra)[1][-1]))
    tool('latex_tables.py', out + '/tables/layout', *cfg['questions'])
    for q in man['questions']:
        c = collections.Counter(r['round'] for r in rows if r['question'] == q and r['kind'] == 'judge')
        print('%s: sources %s; batches %s' % (q, ' '.join(man['questions'][q]['sources']), ', '.join('round %d: %d' % x for x in sorted(c.items()))))
    print('batches: ' + (', '.join('round %d: %d' % (r, len(t)) for r, t in sorted(tasks.items())) or 'none') + '; grouping: %d; held: %d' % (len(gtasks), len(man['held'])))
    sys.exit(3 if stopped else 0)


if __name__ == '__main__':
    main()
