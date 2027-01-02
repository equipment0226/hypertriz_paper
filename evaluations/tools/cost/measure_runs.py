"""Wall clock, tokens and list-price cost of evaluation runs, one eligible finished run per question.

usage: python -I measure_runs.py <sessions dir> <registry file> <collected dir> <prices.json> <out dir>
           [--model ID] [--condition CT] [--questions Q-001,Q-002,...] [--failed Q-00X,...] [--preview]
           [--partial [--activity FOLDER ...]]

Writes attempts.csv, runs.csv, token_tiers.csv, stalls.json, summary.json, table.md and METHOD.md. All seven are
written together and replace the old ones; summary.json holds the SHA-256 of the others and of the price file.
Numbers are written only when every question of the list is settled (one chosen run, or named in --failed after
two attempts). Until then attempts.csv lists the attempts without tokens or cost, and the other tables are empty.
--preview writes the numbers anyway and marks the output as partial (never publish it).
--partial writes a reference for publication from the eligible finished runs alone. Every file name starts with
partial_NNofMM_ and every table says "부분 참고값: N문항 / 계획 M문항". It goes into a folder of its own and adds
conditions.csv (start, end, other sessions running at the same time, silences over 8 minutes). --activity names
folders with session records to count those sessions in: snapshots, or a projects folder of the client. Default: the
sessions folder, which holds only the sessions that were copied.
Exit code: 0 settled or partial reference written, 3 not settled yet (--partial: no finished eligible run, nothing
written), 1 nothing to measure or bad input.
Registry line: name|session id|question|condition|attempt|   (an empty attempt is attempt 1).
"""
import argparse, collections, csv, glob, hashlib, io, json, os, re, statistics, sys
from datetime import datetime, timezone
from decimal import Decimal

STALL_S = 120
DONE = '# 완료'          # first characters of the completion response
TIER_LIMIT = 100000      # the public token table splits requests at this prompt length
KINDS = ('uncached_input', 'cache_write', 'cache_read', 'output')
CELLS = ('uncached_input', 'cache_write_5m', 'cache_write_1h', 'cache_read', 'output')
CONV = (('list_no_cache_discount', '정가, 캐시 할인 없음'), ('cache_rates', '캐시 요금 적용'))
MODEL = 'claude-haiku-5-5'
QUESTIONS = ['Q-%03d' % n for n in list(range(1, 15)) + [16, 17, 19, 30, 31, 32]]
MAX_ATTEMPTS = 2         # PROTOCOL.md, section 6: an unfinished run is run again once
OUTPUTS = ('attempts.csv', 'runs.csv', 'token_tiers.csv', 'stalls.json', 'table.md', 'METHOD.md', 'summary.json')
PARTIAL_OUTPUTS = OUTPUTS[:-1] + ('conditions.csv', 'summary.json')
PARTIAL_NAME = re.compile(r'partial_\d+of\d+_')
SILENCE_S = 480          # conditions.csv: silences longer than 8 minutes
WINDOW_S = 600           # conditions.csv: a session counts as active in a 10-minute window if it wrote a row in it
EVAL_AGENTS = ('triz-worker-', 'triz-replay-', 'ab-judge-', 'ma-judge-', 'baseline-')
STAMP = re.compile(rb'"timestamp": ?"(20[0-9T:.-]{17,24}Z)"')
RUN_ID = re.compile(r'ht-\d{8}-\d{6}-[0-9a-f]{6}')


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def text_of(block):
    c = block.get('content')
    return c if isinstance(c, str) else ' '.join(x.get('text') or '' for x in c or [] if isinstance(x, dict))


def read_transcript(path):
    resp, calls, order, results, rows, models = {}, {}, [], {}, [], collections.Counter()
    q, ledger, last, interrupted = collections.Counter(), [], None, False
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except ValueError:
                q['unreadable_lines'] += 1
                continue
            kind, t = r.get('type'), r.get('timestamp')
            m = r.get('message') if isinstance(r.get('message'), dict) else {}
            blocks = m.get('content') if isinstance(m.get('content'), list) else []
            if kind == 'cost-state':
                ledger.append(r)
            if r.get('subtype') == 'compact_boundary':
                q['compactions'] += 1
            if t:
                what = kind
                if kind == 'user':
                    what = 'tool result' if any(b.get('type') == 'tool_result' for b in blocks) else 'user message'
                rows.append((ts(t), what))
            elif kind in ('assistant', 'user'):
                q['message_rows_without_timestamp'] += 1
            if kind not in ('assistant', 'user'):
                continue
            if kind == 'assistant':
                last = m.get('stop_reason')
                if r.get('isApiErrorMessage') or m.get('model') == '<synthetic>':
                    q['client_error_rows'] += 1
                    continue
                u, mid = m.get('usage'), m.get('id')
                models[m.get('model') or 'unknown'] += 1          # every row, before ids are merged
                if not mid:
                    q['responses_without_id'] += 1
                    mid = '%s#%d' % (path, n)
                old = resp.get(mid)
                if u:
                    w = u.get('cache_creation_input_tokens') or 0
                    w1 = min((u.get('cache_creation') or {}).get('ephemeral_1h_input_tokens') or 0, w)
                    new = {'uncached_input': u.get('input_tokens') or 0, 'cache_write': w, 'cache_write_1h': w1,
                           'cache_read': u.get('cache_read_input_tokens') or 0, 'output': u.get('output_tokens') or 0}
                    if not any(new.values()):
                        new = None                                    # a response of no tokens has no usage
                    if old and old['usage'] and old['usage'] != new:
                        q['ids_whose_rows_disagree_on_usage'] += 1
                else:
                    new = old['usage'] if old else None
                resp[mid] = {'model': m.get('model') or 'unknown', 'usage': new,   # last row of an id wins
                             'time': old['time'] if old else (ts(t) if t else None)}
            interrupted = interrupted or kind == 'user' and any((b.get('text') or '').startswith('[Request interrupted') for b in blocks)
            for b in blocks:
                if b.get('type') == 'tool_use' and b.get('id') not in calls:
                    calls[b['id']] = (b.get('name') or '', ts(t) if t else None)
                    order.append(b['id'])
                elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls:
                    results.setdefault(b['tool_use_id'], (text_of(b), ts(t) if t else None))
    q['responses_without_usage'] = sum(1 for v in resp.values() if not v['usage'])
    return {'resp': resp, 'models': models, 'calls': calls, 'order': order, 'results': results, 'rows': rows,
            'quality': q, 'ledger': ledger[-1] if ledger else None, 'last_stop': last, 'interrupted': interrupted}


def completion(tr):
    hits = [(t, txt) for i, (txt, t) in tr['results'].items()
            if 'triz_' in tr['calls'][i][0] and txt.lstrip().startswith(DONE) and t]
    return min(hits) if hits else (None, '')


def prompt_len(u):
    return u['uncached_input'] + u['cache_write'] + u['cache_read']


def add(responses):
    s = collections.Counter({k: 0 for k in KINDS + ('cache_write_1h',)})
    for v in responses:
        s.update(v['usage'] or {})
    return s


def price(responses, tiers):
    """Each request is priced on its own, in the tier of its prompt length. None if a price is missing."""
    a = b = Decimal(0)
    for v in responses:
        u = v['usage']
        if not u:
            continue
        n = prompt_len(u)
        tier = next((t for t in tiers if t['max_prompt_tokens'] is None or n <= t['max_prompt_tokens']), None)
        p = {k: tier[k]['usd_per_mtok'] for k in ('base_input', 'cache_write_5m', 'cache_write_1h', 'cache_read', 'output')} if tier else {}
        if not p or None in p.values():
            return None, None
        p = {k: Decimal(str(x)) for k, x in p.items()}
        a += n * p['base_input'] + u['output'] * p['output']
        b += (u['uncached_input'] * p['base_input'] + (u['cache_write'] - u['cache_write_1h']) * p['cache_write_5m']
              + u['cache_write_1h'] * p['cache_write_1h'] + u['cache_read'] * p['cache_read'] + u['output'] * p['output'])
    return a / 1000000, b / 1000000


def tier_rows(key, role, responses):
    """Tokens of one role by model and by request tier: enough to recompute both cost conventions."""
    cells = {}
    for v in responses:
        u = v['usage']
        if not u:
            continue
        n = prompt_len(u)
        c = cells.setdefault((v['model'], n > TIER_LIMIT), dict.fromkeys(CELLS, 0) | {'requests': 0, 'longest_prompt': 0})
        c['requests'] += 1
        c['longest_prompt'] = max(c['longest_prompt'], n)
        for k, x in (('uncached_input', u['uncached_input']), ('cache_write_5m', u['cache_write'] - u['cache_write_1h']),
                     ('cache_write_1h', u['cache_write_1h']), ('cache_read', u['cache_read']), ('output', u['output'])):
            c[k] += x
    return [dict(key, role=role, model=m, request_tier='over_100000' if over else 'up_to_100000',
                 requests=c['requests'], longest_prompt=c['longest_prompt'], **{k: c[k] for k in CELLS})
            for (m, over), c in sorted(cells.items())]


def run_folder(question, cond, attempt):
    """Name of the collected folder, as eval_collect_all.sh writes it: no suffix for attempt 1, _r2 for attempt 2."""
    return question + '_' + cond + ('_r%d' % attempt if attempt > 1 else '')


def measure(reg, src, collected, sets, model):
    """Returns (attempt facts, number row, token rows, stalls). Whether the run may be used is judged in judge()."""
    name, question, cond, attempt = reg
    lead = read_transcript(os.path.join(src, 'main.jsonl'))
    workers = []
    for p in sorted(glob.glob(os.path.join(glob.escape(src), 'subagents', 'agent-*.jsonl'))):
        w = read_transcript(p)
        try:
            with open(p[:-6] + '.meta.json', encoding='utf-8') as f:
                w['finished'] = bool(json.load(f).get('finished'))
        except (OSError, ValueError):
            w['finished'] = False
        workers.append(w)
    q = collections.Counter()
    for tr in [lead] + workers:
        q.update(tr['quality'])
    # the model check looks at every row of every file, before message ids are merged
    m_lead = set(lead['models'])
    m_work = set().union(*(w['models'] for w in workers)) if workers else set()
    # a response counts once, also if its id appears in more than one file
    seen = dict(lead['resp'])
    L, W = list(lead['resp'].values()), []
    for w in workers:
        for mid, v in w['resp'].items():
            if mid in seen:
                q['ids_in_more_than_one_file'] += 1
                if seen[mid]['usage'] != v['usage'] or seen[mid]['model'] != v['model']:
                    q['shared_ids_that_disagree'] += 1
            else:
                seen[mid] = v
                W.append(v)
    both = L + W
    solves = [i for i in lead['order'] if lead['calls'][i][0].endswith('triz_solve')]
    t0 = lead['calls'][solves[0]][1] if solves else None
    run_ids = RUN_ID.findall(lead['results'].get(solves[0], ('', None))[0]) if solves else []
    t1, done_text = completion(lead)
    done_ids = set(RUN_ID.findall(done_text))
    w_done = min((t for t, _ in map(completion, workers) if t), default=None)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z') if t else ''
    wall = round(t1 - t0, 1) if t0 and t1 else None

    why = []
    if not solves:
        why.append('no solve call')
    if not t1:
        why.append('no completion response')
    if wall is not None and wall <= 0:
        why.append('end is not after start')
    if t1 and run_ids and done_ids and run_ids[0] not in done_ids:
        why.append('completion belongs to another run')
    if not workers:
        why.append('no workers')
    elif not any(w['resp'] for w in workers):
        why.append('workers without any response')
    if (m_lead | m_work) - {model}:
        why.append('other model: ' + '+'.join(sorted((m_lead | m_work) - {model})))
    if q['responses_without_usage'] or not any(v['usage'] for v in L) or (workers and not any(v['usage'] for w in workers for v in w['resp'].values())):
        why.append('usage missing')
    if q['shared_ids_that_disagree']:
        why.append('same message id with different content in two files')
    facts = {'question': question, 'attempt': attempt, 'name': name, 'run_id': run_ids[0] if run_ids else '',
             't_start': iso(t0), 't_end': iso(t1), 'wall_s': wall, 'workers': len(workers),
             'models_leader': '+'.join(sorted(m_lead)), 'models_workers': '+'.join(sorted(m_work)),
             'responses': len(both), 'responses_without_usage': q['responses_without_usage'], '_why': why,
             '_t': (t0, t1), '_rows': sorted(x for tr in [lead] + workers for x, _ in tr['rows']), '_lead_rows': sorted(x for x, _ in lead['rows']),
             'workers_interrupted': sum(1 for w in workers if w['interrupted'])}

    stalls = []
    if wall and wall > 0:
        ev = sorted(r for tr in [lead] + workers for r in tr['rows'] if t0 <= r[0] <= t1)
        for (a, _), (b, what) in zip(ev, ev[1:]):
            if b - a > STALL_S:
                # the row that ends the gap tells what was being waited for
                stalls.append({'start': iso(a), 'seconds': round(b - a, 1),
                               'ended_by': {'assistant': 'model response', 'tool result': 'tool result'}.get(what, what)})
    stall_s = round(sum(s['seconds'] for s in stalls), 1)
    rounds, fresh = 0, True
    for i in lead['order']:
        n = lead['calls'][i][0]
        if n in ('Agent', 'Task'):
            rounds, fresh = rounds + fresh, False
        elif 'triz_' in n:
            fresh = True
    cdir = os.path.join(collected, run_folder(question, cond, attempt))
    by_run = glob.glob(os.path.join(glob.escape(collected), '*_' + run_ids[0])) if run_ids else []
    if len(by_run) == 1:                    # folders of the newer collector end with the server's run id
        cdir = by_run[0]
    try:
        with open(os.path.join(cdir, 'run.json'), encoding='utf-8') as f:
            col = json.load(f)
    except (OSError, ValueError):
        col = None
    orders = (col or {}).get('orders') or {}
    row = {'question': question, 'attempt': attempt, 'name': name, 't_start': iso(t0), 't_end': iso(t1), 'wall_s': wall,
           'stall_count': len(stalls), 'stall_s': stall_s, 'wall_without_stalls_s': round(wall - stall_s, 1) if wall is not None else None,
           'workers': len(workers), 'rounds': rounds, 'collected_folder_found': col is not None,
           'accepted_orders': orders.get('accepted'), 'issued_orders': orders.get('issued')}
    for label, group in (('leader', L), ('workers', W), ('total', both)):
        s = add(group)
        row['responses_' + label] = len(group)
        for k in KINDS + ('cache_write_1h',):
            row[k + '_' + label] = s[k]
    row['responses_over_100k_prompt'] = sum(1 for v in both if v['usage'] and prompt_len(v['usage']) > TIER_LIMIT)
    for part, test in (('before_solve', lambda t: t0 and t < t0), ('after_done', lambda t: t1 and t > t1)):
        s = add(v for v in both if v['time'] and test(v['time']))
        row['input_side_' + part], row['output_' + part] = sum(s[k] for k in KINDS[:3]), s['output']
    one_model = not (m_lead | m_work) - {model}
    for m, ps in sets.items():
        for (c, _), val in zip(CONV, price(both, ps['tiers']) if one_model else (None, None)):
            row['usd_%s__%s' % (m, c)] = val
    out_col = (col or {}).get('output_tokens_total')
    row['output_minus_collected'] = row['output_total'] - out_col if out_col is not None else None
    # the client's own ledger, if the session was closed before the snapshot
    led = lead['ledger']
    use = (led or {}).get('modelUsage') or {}
    row['ledger_output_tokens'] = sum(u.get('outputTokens') or 0 for u in use.values()) if led else None
    row['ledger_cost_usd'] = round(led.get('totalCostUSD') or 0, 4) if led else None
    row['worker_completion_seen_s_before_t_end'] = round(t1 - w_done, 1) if t1 and w_done else None
    row['workers_not_ended'] = sum(1 for w in workers if w['last_stop'] != 'end_turn')
    row['workers_not_marked_finished'] = sum(1 for w in workers if not w['finished'])
    for k in ('responses_without_id', 'message_rows_without_timestamp', 'unreadable_lines',
              'client_error_rows', 'ids_whose_rows_disagree_on_usage', 'ids_in_more_than_one_file', 'compactions'):
        row[k] = q[k]
    key = {'question': question, 'attempt': attempt, 'name': name}
    return facts, row, tier_rows(key, 'leader', L) + tier_rows(key, 'worker', W), stalls


def long_path(p):
    """Session folders of the client can pass the 260 characters Windows allows by default."""
    p = os.path.abspath(p)
    return '\\\\?\\' + p if os.name == 'nt' and not p.startswith('\\\\?\\') else p


def leading_sessions(folder):
    """{session id: [files]} of a folder of snapshots (<name>/main.jsonl) or a projects folder (<id>.jsonl)."""
    found, root = {}, long_path(folder)
    for n in sorted(os.listdir(root)):
        base = os.path.join(root, n)
        if n.endswith('.jsonl') and os.path.isfile(base):
            sid, main, sub = n[:-6], base, os.path.join(root, n[:-6], 'subagents')
        elif os.path.isfile(os.path.join(base, 'main.jsonl')):
            main, sub = os.path.join(base, 'main.jsonl'), os.path.join(base, 'subagents')
            with open(main, 'rb') as f:
                m = next((m for m in (re.search(rb'"sessionId":"([^"]+)"', l) for l in f) if m), None)
            sid = m.group(1).decode() if m else n
        else:
            continue
        found.setdefault(sid, []).append((main, sub))
    return found


def activity(folders, since):
    """{session id: (evaluation session?, sorted times of its rows)}. Reads time stamps and helper types only."""
    out = {}
    for folder in folders:
        for sid, copies in leading_sessions(folder).items():
            times, is_eval = out.get(sid, (set(), False))
            for main, sub in copies:
                files = [main]
                for n in os.listdir(sub) if os.path.isdir(sub) else []:
                    p = os.path.join(sub, n)
                    if n.endswith('.jsonl'):
                        files.append(p)
                    elif n.endswith('.meta.json'):
                        try:
                            with open(p, encoding='utf-8') as f:
                                is_eval = is_eval or str(json.load(f).get('agentType') or '').startswith(EVAL_AGENTS)
                        except (OSError, ValueError):
                            pass
                for p in files:
                    if os.path.getmtime(p) < since:
                        continue                     # last written before the first run started
                    with open(p, 'rb') as f:
                        for l in f:
                            times.update(STAMP.findall(l))
            out[sid] = (times, is_eval)
    return {s: (e, sorted(ts(x.decode()) for x in t)) for s, (t, e) in out.items()}


def silences(times, t0, t1):
    """Count and sum of the gaps over SILENCE_S between rows in t0..t1."""
    v = [t0] + [x for x in times if t0 < x < t1] + [t1]
    gaps = [b - a for a, b in zip(v, v[1:]) if b - a > SILENCE_S]
    return len(gaps), round(sum(gaps), 1)


def conditions(f, sessions, ct_ids):
    """Facts for the note on the measuring conditions. An unfinished run gets its start and last record only."""
    t0, t1 = f.get('_t') or (None, None)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    row = {k: f.get(k) for k in ('question', 'attempt', 'run_id', 't_start', 't_end', 'wall_s', 'eligible', 'workers', 'workers_interrupted')}
    row['last_record'] = iso(f['_rows'][-1]) if f.get('_rows') else None
    if not t0 or not t1 or t1 <= t0:
        return row
    n = max(1, -int(-(t1 - t0) // WINDOW_S))
    active, seen = [set() for _ in range(n)], {True: set(), False: set()}
    for sid, (is_eval, times) in sessions.items():
        if sid == f['_sid']:
            continue
        is_eval = is_eval or sid in ct_ids
        for x in times:
            if t0 <= x <= t1:
                seen[is_eval].add(sid)
                if is_eval:
                    active[min(int((x - t0) // WINDOW_S), n - 1)].add(sid)
    counts = [len(x) for x in active]
    row.update(other_eval_sessions=len(seen[True]), of_which_ct01=len(seen[True] & ct_ids), other_eval_sessions_mean_per_10min=round(statistics.mean(counts), 1),
               other_eval_sessions_min_per_10min=min(counts), other_eval_sessions_max_per_10min=max(counts), sessions_not_evaluation=len(seen[False]))
    row['silent_over_8min_count'], row['silent_over_8min_s'] = silences(f['_rows'], t0, t1)
    row['leader_silent_over_8min_count'], row['leader_silent_over_8min_s'] = silences(f['_lead_rows'], t0, t1)
    return row


C_FIELDS = ['question', 'attempt', 'run_id', 'eligible', 't_start', 't_end', 'last_record', 'wall_s', 'workers', 'workers_interrupted', 'other_eval_sessions',
            'of_which_ct01', 'other_eval_sessions_mean_per_10min', 'other_eval_sessions_min_per_10min', 'other_eval_sessions_max_per_10min', 'sessions_not_evaluation',
            'silent_over_8min_count', 'silent_over_8min_s', 'leader_silent_over_8min_count', 'leader_silent_over_8min_s']


def choose(facts, questions):
    """Marks every attempt eligible or not and picks at most one per question: the first eligible attempt."""
    for f in facts:
        if f['question'] not in questions:
            f['_why'].append('question not in the list')
        if f['attempt'] > MAX_ATTEMPTS:
            f['_why'].append('beyond the %d attempts of the protocol' % MAX_ATTEMPTS)
        if sum(g['question'] == f['question'] and g['attempt'] == f['attempt'] for g in facts) > 1:
            f['_why'].append('attempt registered more than once')
        elif sum(g['_sid'] == f['_sid'] or g['name'] == f['name'] for g in facts) > 1:
            f['_why'].append('session registered more than once')
    taken = {}
    for f in sorted(facts, key=lambda f: (f['question'], f['attempt'])):
        f['eligible'] = not f['_why']
        f['chosen'] = f['eligible'] and f['question'] not in taken
        if f['chosen']:
            taken[f['question']] = f
            f['reason'] = 'first eligible attempt'
        else:
            f['reason'] = '; '.join(f['_why']) or 'eligible, but attempt %d was chosen first' % taken[f['question']]['attempt']
    return taken


def stats(vals):
    v = [float(x) for x in vals if x is not None]
    if not v:
        return {'n': 0, 'mean': None, 'median': None, 'min': None, 'max': None}
    return {'n': len(v), 'mean': round(statistics.mean(v), 4), 'median': round(statistics.median(v), 4), 'min': round(min(v), 4), 'max': round(max(v), 4)}


def pipe(rows, head, cells, extra=()):
    """One row per run, then mean and median (and extra) of every numeric column."""
    num = lambda x, d: '–' if x is None else format(x, ',.%df' % d)
    out = ['| ' + ' | '.join(h for h, _ in head) + ' |', '|' + '---|' + '---:|' * (len(head) - 1)]
    body = [cells(r) for r in rows]
    for b in body:
        out.append('| ' + b[0] + ' | ' + ' | '.join(num(x, d) for x, (_, d) in zip(b[1:], head[1:])) + ' |')
    for label, fn in (('평균', statistics.mean), ('중앙값', statistics.median)) + tuple(extra):
        cols = [[x for x in c if x is not None] for c in list(zip(*body))[1:]]
        out.append('| ' + label + ' | ' + ' | '.join(num(fn(c) if c else None, max(d, 1) if d == 0 and i < 4 else d)
                   for i, (c, (_, d)) in enumerate(zip(cols, head[1:]))) + ' |')
    return out


def table(rows, sets, model, questions, failed, settled, label_partial='', left_out=()):
    if not rows:
        return '아직 모든 문항이 정해지지 않아 수를 싣지 않는다. 시도의 목록은 attempts.csv에 있다.\n'
    out = [] if settled else ['**중간 집계이다. 공개하거나 인용하지 않는다.**', '']
    first, extra = '문항', ()
    if label_partial:
        out = ['# CT-01 ' + label_partial, '', '계획한 측정의 결과가 아니다. 끝난 적격 실행만 모은 참고값이며, 실행하는 동안 같은 컴퓨터에서 다른 작업이 함께 돌았다(conditions.csv).', '']
        first, extra = '문항 (%s)' % label_partial, (('최소', min), ('최대', max))
    label = lambda r: r['question'] + (' (%d번째 시도)' % r['attempt'] if r['attempt'] > 1 else '')
    col = lambda r, m, c: r['usd_%s__%s' % (m, c)]
    out += ['모델 %s, 문항마다 적격 실행 하나, %d개 중 %d개. 토큰은 천 개, 비용은 미국 달러 단위이다.' % (model, len(questions), len(rows)), '']
    head = [(first, 0), ('작업자 수', 0), ('회차 수', 0), ('통과한 주문', 0), ('소요 시간(분)', 1), ('멈춤 제외(분)', 1),
            ('캐시 안 된 입력', 1), ('캐시 쓰기', 0), ('캐시 읽기', 0), ('출력', 0)] + [('비용: ' + c, 2) for _, c in CONV]
    out += pipe(rows, head, lambda r: [label(r), r['workers'], r['rounds'], r['accepted_orders'], r['wall_s'] / 60, r['wall_without_stalls_s'] / 60]
                + [r[k + '_total'] / 1000 for k in KINDS] + [col(r, model, c) for c, _ in CONV], extra)
    others = [m for m in sets if m != model]
    if others:
        out += ['', '같은 토큰 수에 다른 모델의 단가를 곱한 값(달러). 그 모델로 실행한 비용이 아니다.', '']
        out += pipe(rows, [(first, 0)] + [(m + ': ' + c, 2) for m in others for _, c in CONV],
                    lambda r: [label(r)] + [col(r, m, c) for m in others for c, _ in CONV], extra)
    if failed:
        out += ['', '두 번 모두 실패해 뺀 문항: ' + ', '.join(failed)]
    if left_out:
        out += ['', '빠진 문항과 시도 (%s)' % label_partial, '', '| 문항 | 시도 | 까닭 |', '|---|---:|---|']
        out += ['| %s | %s | %s |' % x for x in left_out]
    return '\n'.join(out) + '\n'


METHOD_PARTIAL = """# %(label)s

This folder is a partial reference, not the planned measurement of %(planned)d questions. It holds the eligible finished runs of %(n)d questions.
- File names start with `partial_NNofMM_` (runs in the table, questions planned). Every CSV has the column `scope`, and summary.json and stalls.json the field `scope`, with the text above. A folder never holds a partial reference and a full result together.
- Runs are judged and chosen by the same rules as in the full measurement (below). Statistics cover the chosen runs only. attempts.csv and the last table of table.md list everything left out with the reason: unfinished, not eligible, not started. An unfinished run has no tokens, time or cost here.
- The %(n)d questions are not a random sample of the %(planned)d, so the mean does not estimate that of the %(planned)d.

## conditions.csv
- `t_start`, `t_end`, `wall_s`: as below. `last_record`: last time stamp of the leader or any worker, also after the end.
- `other_eval_sessions`: other leading sessions that wrote at least one transcript row (leader or helper) between `t_start` and `t_end` and that launched at least one helper whose type starts with %(agents)s (or that are in the CT-01 registry). `of_which_ct01`: those in the CT-01 registry. `..._per_10min`: number of them that wrote a row, per 10-minute window counted from `t_start` (mean, minimum, maximum). Sessions without such a helper are in `sessions_not_evaluation`. Searched in: %(where)s. A session whose record is not there is not counted.
- `silent_over_8min_*`: gaps of more than 8 minutes without a row of the leader or any worker, within `t_start`..`t_end`: number and sum in seconds. `leader_silent_over_8min_*`: the same over the leader's rows alone. The leader writes nothing while it waits for its workers, so those gaps are mostly waiting, not idle time.
- `workers_interrupted`: workers whose transcript holds the client's own row for an interrupted request. Their tokens are counted as far as the transcript has them; the count of a response that was cut off can be too low.

---

"""


METHOD = """# How attempts.csv, runs.csv, token_tiers.csv, summary.json and table.md are computed

Input: one leader transcript (`main.jsonl`) and its worker transcripts (`subagents/agent-*.jsonl`) per run, the registry, the collected folder, and `prices.json`.

## Which runs count
- The list of questions is fixed in the script (the 20 of PROTOCOL.md). The registry gives every attempt; attempt 1 has no suffix in folder names, attempt 2 has `_r2`.
- An attempt is eligible only if all of these hold: one solve call at least and a completion response, for the same run id where both texts show one; end later than start; at least one worker transcript with a response; token usage on every response; no row, of leader or workers, from a model other than `%(model)s`; no message id that two files give with different content; registered once; at most %(max)d attempts; question in the list.
- The model check reads every `assistant` row of every file before message ids are merged, so a worker of another model stays visible even if it shares an id with the leader. Rows the client writes itself for a failed request (`<synthetic>`) are not responses and are counted in `client_error_rows`.
- The first eligible attempt of a question is the chosen one; attempts.csv gives the reason for every attempt. runs.csv, table.md and the statistics hold the chosen runs only, one per question.
- Numbers are written when every question is settled: one chosen run, or declared failed (`--failed`) after %(max)d attempts without an eligible one. summary.json names the failed questions.
- All files of this folder are written in one go; summary.json holds their SHA-256 and that of the price file, and `recompute_cost.py` refuses a folder in which they do not fit.

## Time
- `t_start`: timestamp of the leader's first tool call whose name ends with `triz_solve`.
- `t_end`: timestamp of the first tool result in the leader transcript that answers a `triz_*` call and whose text starts with `%(done)s` (the full first line is `# 완료: 리포트가 준비되었습니다`). Every earlier `triz_next` result starts with `# 하위 에이전트 N개를 띄우세요`, or is a work bundle. No such result: `t_end` is empty and the run is not finished.
- `wall_s` = `t_end - t_start`. The time before the solve call (loading tools) and the leader's closing message are outside it. If a worker's last submit already carried the completion response, `worker_completion_seen_s_before_t_end` gives how much earlier that was.
- Stall: more than %(stall)d s between two consecutive timestamped transcript rows of any type, over the leader and all workers together, within `t_start`..`t_end`. `ended_by` is the kind of row that ended it. A transcript row is written only when a content block is complete, so a stall ended by `model response` can be one long generation (or a wait at the provider) and not idle time: `wall_without_stalls_s` is a lower bound, `wall_s` is the main figure.

## Tokens
- Source: `message.usage` of the `assistant` rows. One API response is written as several rows, one per content block, with the same `message.id`; each id counts once, with the usage of its last row. Ids are also compared across files.
- `uncached_input` = `input_tokens`; `cache_write` = `cache_creation_input_tokens` (`cache_write_1h` is the part with the 1-hour lifetime, the rest is 5-minute); `cache_read` = `cache_read_input_tokens`; `output` = `output_tokens`, which includes thinking tokens.
- All responses of the session count, also those before `t_start` and after `t_end`; `input_side_before_solve`, `output_before_solve`, `input_side_after_done`, `output_after_done` show how much that is.
- The collected output-token figure is `output_tokens_total` in the run's `run.json` (`summary.json` has no token figure). It uses the same rule except that it takes the largest usage of an id; `output_minus_collected` is the difference (0 when the snapshot and the collected folder are of the same moment, empty when `collected_folder_found` is False).
- Not in the transcripts, so not counted: the request that summarises a conversation when it is compacted (`compactions` counts them), failed requests that the client repeated, and side requests of the client. Where a session was closed before the snapshot, `ledger_output_tokens` and `ledger_cost_usd` give the client's own total for comparison; it is written when the session is closed, so it lacks whatever a reopened session did afterwards.

## Cost
- Two conventions. `list_no_cache_discount` (정가, 캐시 할인 없음): (uncached input + cache write + cache read) x base input price + output x output price. `cache_rates` (캐시 요금 적용): each kind at its own listed price, with 5-minute and 1-hour cache writes priced separately.
- Each response is priced on its own. Where a model's price depends on prompt length (Claude Haiku 5.5: up to / over 100,000 tokens, counting cache reads and writes), the response takes the row of its own prompt length, for output too. So a cost cannot be recomputed from the token totals of a run. token_tiers.csv gives the tokens by role (leader, worker), model, request tier (prompt of at most 100,000 tokens, above) and kind (uncached input, 5-minute cache write, 1-hour cache write, cache read, output); `recompute_cost.py` multiplies them by prices.json and compares with the sum over requests in attempts.csv and runs.csv, without rounding.
- A price set that lacks a price for some response's prompt length gives an empty cost for the run.
- The tokens are those of the model that ran. Under another model's prices the result is only a price comparison at equal token counts; tokenizers differ (see `tokenizer_note` in prices.json).

## Counts
- Workers: worker transcripts. Rounds: groups of worker launches separated by a leader `triz_*` call. Accepted orders: `orders.accepted` in the collected `run.json`.
- token_tiers.csv and attempts.csv cover every attempt that has a completion response, also those not chosen; the cost of an attempt with another model is left empty.

## What the numbers are not
- Not a bill. The runs were made through a chat client; the cost is the list price of the tokens in the transcripts.
- Not the cost of an implementation that sends one request per order. On the chat path the whole conversation is read again at every tool round, by the leader and by each worker, so input-side tokens are higher.
- Not a property of the method alone: the time depends on launching about ten workers per round, on the slowest worker of each round, on provider load, and on other sessions running at the same time.
"""


def csv_text(rows, fields):
    f = io.StringIO()
    w = csv.DictWriter(f, fields, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows([{k: format(v, 'f') if isinstance(v, Decimal) else v for k, v in r.items()} for r in rows])
    return '\ufeff' + f.getvalue()


def write_all(out, files, prefix=''):
    """Old outputs go first, so a file of an earlier run can never stand beside a new summary."""
    os.makedirs(out, exist_ok=True)
    for n in os.listdir(out):
        if (PARTIAL_NAME.match(n) and PARTIAL_NAME.sub('', n, count=1) in PARTIAL_OUTPUTS) if prefix else n in OUTPUTS:
            os.remove(os.path.join(out, n))
    for n in PARTIAL_OUTPUTS if prefix else OUTPUTS:                       # summary.json is last
        with open(os.path.join(out, prefix + n), 'w', encoding='utf-8', newline='') as f:
            f.write(files[n])


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(usage=__doc__)
    for a in ('sessions', 'registry', 'collected', 'prices', 'out'):
        ap.add_argument(a)
    ap.add_argument('--model', default=MODEL)
    ap.add_argument('--condition', default='CT')
    ap.add_argument('--questions', default=','.join(QUESTIONS))
    ap.add_argument('--failed', default='')
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--partial', action='store_true')
    ap.add_argument('--activity', action='append')
    a = ap.parse_args()
    if a.partial and a.preview:
        sys.exit('--partial and --preview exclude each other')
    there = os.listdir(a.out) if os.path.isdir(a.out) else []
    if any(n in OUTPUTS for n in there) if a.partial else any(PARTIAL_NAME.match(n) for n in there):
        sys.exit('the output folder holds a %s result: use another folder' % ('full' if a.partial else 'partial'))
    for d in a.activity or []:
        if not os.path.isdir(long_path(d)):
            sys.exit('no such folder for --activity')
    questions = a.questions.split(',')
    if len(set(questions)) != len(questions):
        sys.exit('a question is listed twice')
    raw_prices = open(a.prices, 'rb').read()
    sets = json.loads(raw_prices)['price_sets']
    if a.model not in sets:
        sys.exit('no price set for ' + a.model)
    regs, other = [], 0
    with open(a.registry, encoding='utf-8') as f:
        for n, l in enumerate(f, 1):
            if not l.strip() or l.startswith('#'):
                continue
            c = [x.strip() for x in l.strip().split('|')] + [''] * 6
            if c[3] != a.condition:
                other += 1
                continue
            if c[4] and not re.fullmatch(r'[1-9]\d*', c[4]):
                sys.exit('registry line %d: attempt is not a number' % n)
            regs.append((c[1], (c[0], c[2], c[3], int(c[4] or 1))))

    facts, rows, tiers, stalls = [], {}, {}, {}
    for sid, reg in regs:
        name, question, _, attempt = reg
        src = os.path.join(a.sessions, name)
        if os.path.isfile(os.path.join(src, 'main.jsonl')):
            f, row, token_rows, st = measure(reg, src, a.collected, sets, a.model)
            rows[id(f)], tiers[id(f)] = row, token_rows
            if st:
                stalls['%s attempt %d' % (question, attempt)] = st
        else:
            f = {'question': question, 'attempt': attempt, 'name': name, '_why': ['no snapshot']}
        f['_sid'] = sid
        facts.append(f)
    taken = choose(facts, questions)
    facts.sort(key=lambda f: (f['question'], f['attempt'], f['name']))
    failed = [q for q in a.failed.split(',') if q]
    for q in failed:
        if q in taken or sum(f['question'] == q for f in facts) < MAX_ATTEMPTS:
            sys.exit(q + ' cannot be declared failed: it has an eligible run or fewer than %d attempts' % MAX_ATTEMPTS)
    open_q = [q for q in questions if q not in taken and q not in failed]
    settled = not open_q and bool(taken)
    if a.partial and settled:
        sys.exit('every question is settled: write the full result, without --partial')
    if a.partial and not taken:
        for f in facts:
            print(f['question'], 'attempt', f['attempt'], f['name'], '|', f['reason'])
        print('no finished eligible run: nothing written')
        return 3 if rows else 1
    show = settled or a.preview or a.partial

    ended = [f for f in facts if f.get('t_end')] if show else []
    chosen = [rows[id(taken[q])] for q in questions if q in taken] if show else []
    usd = ['usd_%s__%s' % (m, c) for m in sets for c, _ in CONV]
    for f in ended:
        f.update({k: rows[id(f)][k] for k in usd})
    a_fields = ['question', 'attempt', 'name', 'run_id', 't_start', 't_end', 'wall_s', 'workers', 'models_leader', 'models_workers',
                'responses', 'responses_without_usage', 'eligible', 'chosen', 'reason'] + usd
    t_fields = ['question', 'attempt', 'name', 'role', 'model', 'request_tier', 'requests', 'longest_prompt'] + list(CELLS)
    fields = ['wall_s', 'wall_without_stalls_s', 'workers', 'rounds', 'accepted_orders']
    fields += [k + '_' + g for g in ('leader', 'workers', 'total') for k in KINDS] + usd
    hide = () if show else ('responses', 'responses_without_usage', 'wall_s')
    files = {'attempts.csv': csv_text([{k: v for k, v in f.items() if k not in hide} for f in facts], a_fields),
             'runs.csv': csv_text(chosen, list(chosen[0]) if chosen else ['question', 'attempt', 'name']),
             'token_tiers.csv': csv_text([r for f in ended for r in tiers[id(f)]], t_fields),
             'stalls.json': json.dumps(stalls if show else {}, ensure_ascii=False, indent=1),
             'table.md': table(chosen, sets, a.model, questions, failed, settled),
             'METHOD.md': METHOD % {'done': DONE, 'stall': STALL_S, 'model': a.model, 'max': MAX_ATTEMPTS}}
    prefix, scope = '', ''
    if a.partial:
        scope = '부분 참고값: %d문항 / 계획 %d문항' % (len(chosen), len(questions))
        prefix = 'partial_%02dof%02d_' % (len(chosen), len(questions))
        absent = [{'question': q, 'attempt': '', 'eligible': False, 'chosen': False, 'reason': 'not started'}
                  for q in questions if not any(f['question'] == q for f in facts)]
        listed = sorted(facts + absent, key=lambda f: (f['question'], str(f['attempt'])))
        mark = lambda rs: [dict(r, scope=scope) for r in rs]
        starts = [f['_t'][0] for f in facts if f.get('_t') and f['_t'][0]]
        sessions = activity(a.activity or [a.sessions], min(starts) if starts else 0)
        where = 'the session records of the client on the measuring computer' if a.activity else 'the sessions copied for the evaluation'
        ct_ids = {f['_sid'] for f in facts}
        files = {'attempts.csv': csv_text(mark(listed), ['scope'] + a_fields),
                 'runs.csv': csv_text(mark(chosen), ['scope'] + list(chosen[0])),
                 'token_tiers.csv': csv_text(mark(r for f in ended for r in tiers[id(f)]), ['scope'] + t_fields),
                 'conditions.csv': csv_text(mark(conditions(f, sessions, ct_ids) for f in facts), ['scope'] + C_FIELDS),
                 'stalls.json': json.dumps({'scope': scope, 'stalls': stalls}, ensure_ascii=False, indent=1),
                 'table.md': table(chosen, sets, a.model, questions, failed, True, scope, [(f['question'], f['attempt'] or '–', f['reason']) for f in listed if not f['chosen']]),
                 'METHOD.md': METHOD_PARTIAL % {'label': scope, 'n': len(chosen), 'planned': len(questions), 'where': where, 'agents': ', '.join('`%s`' % x for x in EVAL_AGENTS)} + files['METHOD.md']}
    sha = lambda b: hashlib.sha256(b).hexdigest()
    summary = {'status': 'settled' if settled else 'partial, not for publication', 'model': a.model, 'condition': a.condition,
               'questions': questions, 'attempts': len(facts), 'chosen': {q: taken[q]['attempt'] for q in questions if q in taken},
               'failed': failed, 'not_settled': open_q,
               'not_eligible': ['%s attempt %d: %s' % (f['question'], f['attempt'], f['reason']) for f in facts if not f['eligible']],
               'statistics_over_chosen_runs': {k: stats([r[k] for r in chosen]) for k in fields} if chosen else None,
               'stall_limit_s': STALL_S, 'prices_sha256': sha(raw_prices),
               'files_sha256': {prefix + n: sha(x.encode('utf-8')) for n, x in files.items()}}
    if a.partial:
        summary = {'scope': scope, **summary, 'status': 'partial reference', 'not_started': [f['question'] for f in absent]}
    files['summary.json'] = json.dumps(summary, ensure_ascii=False, indent=1)
    write_all(a.out, files, prefix)
    for f in facts:
        print(f['question'], 'attempt', f['attempt'], f['name'], '| eligible', f['eligible'], '| chosen', f['chosen'], '|', f['reason'])
    print('questions settled: %d of %d; registry rows of other conditions: %d' % (len(questions) - len(open_q), len(questions), other))
    if not rows:
        print('ERROR: no transcript was read')
        return 1
    if a.partial:
        print(scope + ' | files ' + prefix + '*')
        return 0
    return 0 if settled else 3


if __name__ == '__main__':
    sys.exit(main())
