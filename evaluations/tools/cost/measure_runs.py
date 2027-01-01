"""Wall clock, tokens and list-price cost of finished evaluation runs.

usage: python -I measure_runs.py <sessions dir> <registry file> <collected dir> <prices.json> <out dir>
Writes runs.csv, summary.json, table.md and METHOD.md into the out dir.
"""
import collections, csv, glob, json, os, statistics, sys
from datetime import datetime, timezone

STALL_S = 120
DONE = '# 완료'          # first characters of the completion response
KINDS = ('uncached_input', 'cache_write', 'cache_read', 'output')
CONV = (('list_no_cache_discount', '정가, 캐시 할인 없음'), ('cache_rates', '캐시 요금 적용'))


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def text_of(block):
    c = block.get('content')
    return c if isinstance(c, str) else ' '.join(x.get('text') or '' for x in c or [] if isinstance(x, dict))


def read_transcript(path):
    resp, calls, order, results, rows = {}, {}, [], {}, []
    q, ledger, last = collections.Counter(), [], None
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
                if not mid:
                    q['responses_without_id'] += 1
                    mid = '%s#%d' % (path, n)
                old = resp.get(mid)
                if u:
                    w = u.get('cache_creation_input_tokens') or 0
                    w1 = min((u.get('cache_creation') or {}).get('ephemeral_1h_input_tokens') or 0, w)
                    new = {'uncached_input': u.get('input_tokens') or 0, 'cache_write': w, 'cache_write_1h': w1,
                           'cache_read': u.get('cache_read_input_tokens') or 0, 'output': u.get('output_tokens') or 0}
                    if old and old['usage'] and old['usage'] != new:
                        q['ids_whose_rows_disagree_on_usage'] += 1
                else:
                    new = old['usage'] if old else None
                resp[mid] = {'model': m.get('model') or 'unknown', 'usage': new,   # last row of an id wins
                             'time': old['time'] if old else (ts(t) if t else None)}
            for b in blocks:
                if b.get('type') == 'tool_use' and b.get('id') not in calls:
                    calls[b['id']] = (b.get('name') or '', ts(t) if t else None)
                    order.append(b['id'])
                elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls:
                    results.setdefault(b['tool_use_id'], (text_of(b), ts(t) if t else None))
    q['responses_without_usage'] = sum(1 for v in resp.values() if not v['usage'])
    return {'resp': resp, 'calls': calls, 'order': order, 'results': results, 'rows': rows,
            'quality': q, 'ledger': ledger[-1] if ledger else None, 'last_stop': last}


def completion(tr):
    hits = [t for i, (txt, t) in tr['results'].items()
            if 'triz_' in tr['calls'][i][0] and txt.lstrip().startswith(DONE) and t]
    return min(hits) if hits else None


def add(responses):
    s = collections.Counter({k: 0 for k in KINDS + ('cache_write_1h',)})
    for v in responses:
        s.update(v['usage'] or {})
    return s


def price(responses, tiers):
    """Each response is priced on its own, in the tier of its prompt length. None if a price is missing."""
    a = b = 0.0
    for v in responses:
        u = v['usage']
        if not u:
            continue
        prompt = u['uncached_input'] + u['cache_write'] + u['cache_read']
        tier = next((t for t in tiers if t['max_prompt_tokens'] is None or prompt <= t['max_prompt_tokens']), None)
        p = {k: tier[k]['usd_per_mtok'] for k in ('base_input', 'cache_write_5m', 'cache_write_1h', 'cache_read', 'output')} if tier else {}
        if not p or None in p.values():
            return None, None
        a += prompt * p['base_input'] + u['output'] * p['output']
        b += (u['uncached_input'] * p['base_input'] + (u['cache_write'] - u['cache_write_1h']) * p['cache_write_5m']
              + u['cache_write_1h'] * p['cache_write_1h'] + u['cache_read'] * p['cache_read'] + u['output'] * p['output'])
    return a / 1e6, b / 1e6


def measure(reg, src, collected, sets):
    name, _, question, cond, rep = reg[:5]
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
    # a response counts once, also if its id appears in more than one file
    seen = set(lead['resp'])
    L, W = list(lead['resp'].values()), []
    for w in workers:
        for mid, v in w['resp'].items():
            if mid in seen:
                q['ids_in_more_than_one_file'] += 1
            else:
                seen.add(mid)
                W.append(v)
    both = L + W
    t0 = next((lead['calls'][i][1] for i in lead['order'] if lead['calls'][i][0].endswith('triz_solve')), None)
    t1 = completion(lead)
    done = bool(t0 and t1)
    w_done = min((t for t in map(completion, workers) if t), default=None)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z') if t else ''

    stalls = []
    if done:
        ev = sorted(r for tr in [lead] + workers for r in tr['rows'] if t0 <= r[0] <= t1)
        for (a, _), (b, what) in zip(ev, ev[1:]):
            if b - a > STALL_S:
                # the row that ends the gap tells what was being waited for
                stalls.append({'start': iso(a), 'seconds': round(b - a, 1),
                               'ended_by': {'assistant': 'model response', 'tool result': 'tool result'}.get(what, what)})
    rounds, fresh = 0, True
    for i in lead['order']:
        n = lead['calls'][i][0]
        if n in ('Agent', 'Task'):
            rounds, fresh = rounds + fresh, False
        elif 'triz_' in n:
            fresh = True
    cdir = os.path.join(collected, question + '_' + cond + ('_r' + rep if rep else ''))
    try:
        with open(os.path.join(cdir, 'run.json'), encoding='utf-8') as f:
            col = json.load(f)
    except (OSError, ValueError):
        col = {}
    row = {'name': name, 'question': question, 'condition': cond, 'repeat': rep or '1', 'finished': done,
           'models_leader': '+'.join(sorted({v['model'] for v in L})), 'models_workers': '+'.join(sorted({v['model'] for v in W})),
           't_solve': iso(t0), 't_done': iso(t1),
           'wall_s': round(t1 - t0, 1) if done else None,
           'stall_count': len(stalls) if done else None,
           'stall_s': round(sum(s['seconds'] for s in stalls), 1) if done else None,
           'wall_without_stalls_s': round(t1 - t0 - sum(s['seconds'] for s in stalls), 1) if done else None,
           'workers': len(workers), 'rounds': rounds,
           'accepted_orders': (col.get('orders') or {}).get('accepted'), 'issued_orders': (col.get('orders') or {}).get('issued')}
    for label, group in (('leader', L), ('workers', W), ('total', both)):
        s = add(group)
        row['responses_' + label] = len(group)
        for k in KINDS + ('cache_write_1h',):
            row[k + '_' + label] = s[k]
    row['responses_over_100k_prompt'] = sum(1 for v in both if v['usage'] and sum(v['usage'][k] for k in KINDS[:3]) > 100000)
    for part, test in (('before_solve', lambda t: t0 and t < t0), ('after_done', lambda t: t1 and t > t1)):
        s = add(v for v in both if v['time'] and test(v['time']))
        row['input_side_' + part], row['output_' + part] = sum(s[k] for k in KINDS[:3]), s['output']
    for m, ps in sets.items():
        for (c, _), val in zip(CONV, price(both, ps['tiers'])):
            row['usd_%s__%s' % (m, c)] = round(val, 4) if val is not None else None
    out_col = col.get('output_tokens_total')
    row['collected_output_tokens'] = out_col
    row['output_minus_collected'] = row['output_total'] - out_col if out_col is not None else None
    # the client's own ledger, if the session was closed before the snapshot
    led = lead['ledger']
    use = (led or {}).get('modelUsage') or {}
    row['ledger_output_tokens'] = sum(u.get('outputTokens') or 0 for u in use.values()) if led else None
    row['ledger_cost_usd'] = round(led.get('totalCostUSD') or 0, 4) if led else None
    row['worker_completion_seen_s_before_t_done'] = round(t1 - w_done, 1) if t1 and w_done else None
    row['workers_not_ended'] = sum(1 for w in workers if w['last_stop'] != 'end_turn')
    row['workers_not_marked_finished'] = sum(1 for w in workers if not w['finished'])
    for k in ('responses_without_usage', 'responses_without_id', 'message_rows_without_timestamp', 'unreadable_lines',
              'client_error_rows', 'ids_whose_rows_disagree_on_usage', 'ids_in_more_than_one_file', 'compactions'):
        row[k] = q[k]
    return row, stalls


def stats(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return {'n': 0, 'mean': None, 'median': None, 'min': None, 'max': None}
    return {'n': len(v), 'mean': round(statistics.mean(v), 4), 'median': round(statistics.median(v), 4), 'min': min(v), 'max': max(v)}


def group_key(r):
    return '+'.join(sorted(set((r['models_leader'] + '+' + r['models_workers']).split('+')) - {''})), r['condition']


def pipe(rows, head, cells):
    """One row per run, then mean and median of every numeric column."""
    num = lambda x, d: '–' if x is None else format(x, ',.%df' % d)
    out = ['| ' + ' | '.join(h for h, _ in head) + ' |', '|' + '---|' + '---:|' * (len(head) - 1)]
    body = [cells(r) for r in rows]
    for b in body:
        out.append('| ' + b[0] + ' | ' + ' | '.join(num(x, d) for x, (_, d) in zip(b[1:], head[1:])) + ' |')
    for label, fn in (('평균', statistics.mean), ('중앙값', statistics.median)):
        cols = [[x for x in c if x is not None] for c in list(zip(*body))[1:]]
        out.append('| ' + label + ' | ' + ' | '.join(num(fn(c) if c else None, max(d, 1) if d == 0 and i < 4 else d)
                   for i, (c, (_, d)) in enumerate(zip(cols, head[1:]))) + ' |')
    return out


def table(rows, sets):
    out = []
    groups = collections.defaultdict(list)
    for r in rows:
        if r['finished']:
            groups[group_key(r)].append(r)
    label = lambda r: r['question'] + (' (%s회차)' % r['repeat'] if r['repeat'] != '1' else '')
    for (model, cond), rs in sorted(groups.items()):
        rs.sort(key=lambda r: (r['question'], int(r['repeat'])))
        own = model if model in sets else None
        col = lambda r, m, c: r['usd_%s__%s' % (m, c)]
        out += ['모델 %s, 조건 %s, 끝난 실행 %d개. 토큰은 천 개, 비용은 미국 달러 단위이다.' % (model, cond, len(rs)), '']
        head = [('문항', 0), ('작업자 수', 0), ('회차 수', 0), ('통과한 주문', 0), ('소요 시간(분)', 1), ('멈춤 제외(분)', 1),
                ('캐시 안 된 입력', 1), ('캐시 쓰기', 0), ('캐시 읽기', 0), ('출력', 0)]
        if own:
            head += [('비용: ' + c, 2) for _, c in CONV]
        out += pipe(rs, head, lambda r: [label(r), r['workers'], r['rounds'], r['accepted_orders'], r['wall_s'] / 60, r['wall_without_stalls_s'] / 60]
                    + [r[k + '_total'] / 1000 for k in KINDS] + ([col(r, own, c) for c, _ in CONV] if own else []))
        others = [m for m in sets if m != own]
        if others:
            out += ['', '같은 토큰 수에 다른 모델의 단가를 곱한 값(달러). 그 모델로 실행한 비용이 아니다.', '']
            out += pipe(rs, [('문항', 0)] + [(m + ': ' + c, 2) for m in others for _, c in CONV],
                        lambda r: [label(r)] + [col(r, m, c) for m in others for c, _ in CONV])
        out.append('')
    left = [label(r) + ' ' + r['condition'] for r in rows if not r['finished']]
    if left:
        out += ['끝나지 않아 뺀 실행: ' + ', '.join(left), '']
    return '\n'.join(out) if out else '끝난 실행이 없다.\n'


METHOD = """# How runs.csv, summary.json and table.md are computed

Input: one leader transcript (`main.jsonl`) and its worker transcripts (`subagents/agent-*.jsonl`) per run, the registry, the collected folder, and `prices.json`.

## Time
- `t_solve`: timestamp of the leader's first tool call whose name ends with `triz_solve`.
- `t_done`: timestamp of the first tool result in the leader transcript that answers a `triz_*` call and whose text starts with `%(done)s` (the full first line is `# 완료: 리포트가 준비되었습니다`). Every earlier `triz_next` result starts with `# 하위 에이전트 N개를 띄우세요`, or is a work bundle. No such result: `t_done` is empty and the run is not finished.
- `wall_s` = `t_done - t_solve`. The time before the solve call (loading tools) and the leader's closing message are outside it. If a worker's last submit already carried the completion response, `worker_completion_seen_s_before_t_done` gives how much earlier that was.
- Stall: more than %(stall)d s between two consecutive timestamped transcript rows of any type, over the leader and all workers together, within `t_solve`..`t_done`. `ended_by` is the kind of row that ended it. A transcript row is written only when a content block is complete, so a stall ended by `model response` can be one long generation (or a wait at the provider) and not idle time: `wall_without_stalls_s` is a lower bound, `wall_s` is the main figure.

## Tokens
- Source: `message.usage` of the `assistant` rows. One API response is written as several rows, one per content block, with the same `message.id`; each id counts once, with the usage of its last row. Ids are also compared across files.
- `uncached_input` = `input_tokens`; `cache_write` = `cache_creation_input_tokens` (`cache_write_1h` is the part with the 1-hour lifetime, the rest is 5-minute); `cache_read` = `cache_read_input_tokens`; `output` = `output_tokens`, which includes thinking tokens.
- All responses of the session count, also those before `t_solve` and after `t_done`; `input_side_before_solve`, `output_before_solve`, `input_side_after_done`, `output_after_done` show how much that is.
- The collected output-token figure is `output_tokens_total` in the run's `run.json` (`summary.json` has no token figure). It uses the same rule except that it takes the largest usage of an id; `output_minus_collected` is the difference (0 when the snapshot and the collected folder are of the same moment).
- Not in the transcripts, so not counted: the request that summarises a conversation when it is compacted (`compactions` counts them), failed requests that the client repeated, and side requests of the client. Where a session was closed before the snapshot, `ledger_output_tokens` and `ledger_cost_usd` give the client's own total for comparison; it is written when the session is closed, so it lacks whatever a reopened session did afterwards.

## Cost
- Two conventions. `list_no_cache_discount` (정가, 캐시 할인 없음): (uncached input + cache write + cache read) x base input price + output x output price. `cache_rates` (캐시 요금 적용): each kind at its own listed price, with 5-minute and 1-hour cache writes priced separately.
- Each response is priced on its own. Where a model's price depends on prompt length (Claude Haiku 5.5: up to / over 100,000 tokens, counting cache reads and writes), the response takes the row of its own prompt length, for output too. So a cost cannot be recomputed from the token totals; `responses_over_100k_prompt` counts the responses above that limit.
- A price set that lacks a price for some response's prompt length gives an empty cost for the run.
- The tokens are those of the model that ran. Under another model's prices the result is only a price comparison at equal token counts; tokenizers differ (see `tokenizer_note` in prices.json).

## Counts
- Workers: worker transcripts. Rounds: groups of worker launches separated by a leader `triz_*` call. Accepted orders: `orders.accepted` in the collected `run.json`.
- `summary.json`: finished runs only, grouped by the model ids seen in leader and workers, and by condition.

## What the numbers are not
- Not a bill. The runs were made through a chat client; the cost is the list price of the tokens in the transcripts.
- Not the cost of an implementation that sends one request per order. On the chat path the whole conversation is read again at every tool round, by the leader and by each worker, so input-side tokens are higher.
- Not a property of the method alone: the time depends on launching about ten workers per round, on the slowest worker of each round, on provider load, and on other sessions running at the same time.
"""


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    sessions, registry, collected, prices, out = sys.argv[1:]
    with open(prices, encoding='utf-8') as f:
        sets = json.load(f)['price_sets']
    rows, stalls, missing = [], {}, []
    with open(registry, encoding='utf-8') as f:
        regs = [l.strip().split('|') for l in f if l.strip() and not l.startswith('#')]
    for reg in regs:
        reg += [''] * (6 - len(reg))
        src = os.path.join(sessions, reg[0])
        if not os.path.isfile(os.path.join(src, 'main.jsonl')):
            missing.append(reg[0])
            continue
        row, st = measure(reg, src, collected, sets)
        rows.append(row)
        if st:
            stalls[reg[0]] = st
    os.makedirs(out, exist_ok=True)
    if rows:
        with open(os.path.join(out, 'runs.csv'), 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    groups = collections.defaultdict(list)
    for r in rows:
        if r['finished']:
            groups[group_key(r)].append(r)
    fields = ['wall_s', 'wall_without_stalls_s', 'workers', 'rounds', 'accepted_orders']
    fields += [k + '_' + g for g in ('leader', 'workers', 'total') for k in KINDS]
    fields += ['usd_%s__%s' % (m, c) for m in sets for c, _ in CONV]
    summary = {'groups': [dict(model=m, condition=c, n=len(rs), runs=[r['name'] for r in rs],
                               **{k: stats([r[k] for r in rs]) for k in fields}) for (m, c), rs in sorted(groups.items())],
               'not_finished': [r['name'] for r in rows if not r['finished']],
               'snapshot_missing': missing, 'stalls_over_%d_s' % STALL_S: stalls}
    with open(os.path.join(out, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'table.md'), 'w', encoding='utf-8') as f:
        f.write(table(rows, sets))
    with open(os.path.join(out, 'METHOD.md'), 'w', encoding='utf-8') as f:
        f.write(METHOD % {'done': DONE, 'stall': STALL_S})
    for r in rows:
        print(r['name'], 'finished' if r['finished'] else 'not finished', r['wall_s'], 'output', r['output_total'],
              'vs collected', r['output_minus_collected'])
    if missing:
        print('no snapshot:', ', '.join(missing))


if __name__ == '__main__':
    main()
