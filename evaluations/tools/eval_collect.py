#!/usr/bin/env python3
"""Turn the local transcripts of one evaluation run into publishable records.

usage: python -I eval_collect.py <session folder> <output run folder>
         --question Q-004 --condition A [--repeat 2] [--status-file f] [--report-file f]
         [--input-file Q004_input.json] [--replay-file replay.json] [--attempt 1]
         [--replay-agent triz-replay-q004-b]

One output folder holds one server run. Calls of another run found in the same session are
listed in run.json (other_runs) and archived apart; they never enter answers/ or the counts.
answers/ holds confirmed acceptances only; what the server may or may not have recorded goes to
unconfirmed/. The output folder is rebuilt as a whole, and refused when it holds another run.

What is deliberately NOT written: the server's instruction text (bundles give
only order id -> stage name), correction messages, file-system paths, account
data, e-mail addresses, session ids and connector ids.
See EVAL_COLLECT_README.md for every output field.
"""
import argparse
import collections
import csv
import glob
import json
import os
import re
import shutil
import sys

EXPECTED_MODEL = 'claude-haiku-4-5-20251001'
REPLAY_MODEL = 'claude-sonnet-5-6'      # allowed for a transcribing replay worker only, see model_roles()
REPLAY_TOOLS = {'mcp__hypertriz__triz_next', 'mcp__hypertriz__triz_submit'}
REPLAY_AGENT = 'triz-replay-'           # agent types of replay workers start like this
NOT_A_MODEL = '<synthetic>'             # the app's own notices; no model answered
SKIP_ROW = re.compile(r'\{"type":"(?:api-request|data-flow-records)')  # large rows that are never read
ALLOWED_HELPER_TOOLS = {'mcp__hypertriz__' + n for n in (
    'triz_next', 'triz_submit', 'triz_status', 'triz_search_effects', 'triz_lookup')}
OID = r'[A-Za-z0-9_\-]+~[a-z0-9]+'
RUN_ID = re.compile(r'ht-\d{8}-\d{6}-[0-9a-f]{6}')

# Stage names exactly as the server prints them.
ST_REDEFINE, ST_RESOURCE = '문제 재정의', '자원과 범위 분석'
ST_PICK_SCOPE, ST_EXPAND = '분석할 범위 고르기', '문제 확장 분석'
ST_TC, ST_PC, ST_FUNCTION = '기술적 모순 분류', '물리적 모순 분류', '기능 분석'
ST_MERGE, ST_PICK_SOLUTION = '같은 해법 묶기', '연구할 해법 고르기'
ST_FOS, ST_FOS_CHILD = '다른 분야 해법 찾기', '후보의 다른 분야 사례 찾기'
ST_EFFECT, ST_RESEARCH, ST_REVIEW = '과학효과 적용', '심층 연구', '실행안 검토'
ST_SUMMARY, ST_DUP, ST_PATENT, ST_QA = '핵심 요약', '남은 중복 찾기', '특허 방향', '예상 질문과 답'
# ideation stage -> the list field that holds one raw idea per element
IDEATION = {'모순행렬 발상': 'ideas', '분리원리 발상': 'ideas', '표준해 발상': 'applications',
            '진화경향 발상': 'applications', '트리밍 발상': 'applications',
            '알려진 해법 모으기': 'solutions'}


# ---------------------------------------------------------------- sanitising
UUID = re.compile(r'(?:local_)?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
EMAIL = re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}')
LOCAL_URL = re.compile(r'(?:file:/+|https?://(?:localhost|127\.0\.0\.1|\[::1\])(?=[:/\s]|$))[^\s"\'<>)\]]*', re.I)
# A drive path: what follows the drive must look like a path, up to a quote or line end
# (Windows paths may contain spaces, so the rest of a path with a user folder goes too).
WIN_PATH = re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/](?:[^\\/:*?"<>|\r\n]+[\\/])*[^\\/:*?"<>|\r\n\s,;)]*')
NIX_PATH = re.compile(r'(?<![\w.:/])/(?:c|home|Users|tmp|var|root|opt|mnt|private|usr|etc|srv|app|data)/[^\s"\'<>,;)\]]+')


def _home_names():
    """Account names of this machine, read at run time so none is written here."""
    names = {os.path.basename(os.path.expanduser('~')), os.environ.get('USERNAME', ''), os.environ.get('USER', '')}
    return sorted((n for n in names if len(n) >= 4), key=len, reverse=True)


HOME_NAMES = _home_names()


class Cleaner:
    def __init__(self):
        self.hits = collections.Counter()

    def text(self, s):
        for label, rx, rep in (('local_url', LOCAL_URL, '[local url removed]'),
                               ('path', WIN_PATH, '[path removed]'),
                               ('path', NIX_PATH, '[path removed]'),
                               ('email', EMAIL, '[email removed]'),
                               ('id', UUID, '[id removed]')):
            s, n = rx.subn(rep, s)
            if n:
                self.hits[label] += n
        for name in HOME_NAMES:
            s, n = re.subn(re.escape(name), '[name removed]', s, flags=re.I)
            if n:
                self.hits['name'] += n
        return s

    def value(self, v):
        if isinstance(v, str):
            return self.text(v)
        if isinstance(v, list):
            return [self.value(x) for x in v]
        if isinstance(v, dict):
            return {self.text(k): self.value(x) for k, x in v.items()}
        return v


def tool_name(name):
    """Replace the connector id; other servers lose their id as well."""
    if re.match(r'mcp__.+__triz_\w+$', name):
        return 'mcp__hypertriz__' + name.rsplit('__', 1)[1]
    return re.sub(r'^mcp__[0-9a-fA-F\-]{36}__', 'mcp__other__', name)


# ------------------------------------------------------------ tolerant parsing
DEC = json.JSONDecoder(strict=False)  # strict=False: raw line breaks inside strings


def _close_brackets(seg):
    """Balance brackets: drop spurious closers, add missing ones.

    A closer is taken as spurious when it matches nothing, when it would end the
    whole value although more content follows, or when what follows still belongs
    to the container it would close (an array element after the closer).
    """
    out, stack, in_str, esc = [], [], False, False
    for i, ch in enumerate(seg):
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in '{[':
            stack.append('}' if ch == '{' else ']')
        elif ch in '}]':
            if ch not in stack:
                continue
            k = len(stack) - 1 - stack[::-1].index(ch)  # the opener it would close
            rest = seg[i + 1:]
            if k == 0 and len(rest.strip('}],{"\u200b \t\r\n')) > 0:
                continue
            if k > 0 and stack[k - 1] == '}' and re.match(r'\s*,\s*(?:\{|"(?:[^"\\]|\\.)*"\s*[,\]])', rest):
                continue  # an object cannot go on with a bare element
            while len(stack) - 1 > k:
                out.append(stack.pop())
            stack.pop()
            out.append(ch)
            if not stack:
                return ''.join(out)
            continue
        out.append(ch)
    if in_str:
        out.append('"')
    body = ''.join(out).rstrip('\u200b \t\r\n,')
    return body + ''.join(reversed(stack))


def _append_closers(raw):
    """Add the brackets still open at the end; None if something else is wrong."""
    stack, in_str, esc = [], False, False
    for ch in raw:
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in '{[':
            stack.append('}' if ch == '{' else ']')
        elif ch in '}]':
            if not stack or stack.pop() != ch:
                return None
    return None if in_str or not stack else raw + ''.join(reversed(stack))


def parse_answers(raw, held=()):
    """-> list of (key, answer or None, size in characters, how, repair).

    how: 'strict'      the string is valid JSON (or arrived as an object)
         'raw_decode'  valid JSON followed by extra characters
         'repaired'    brackets were missing or spurious
         'failed'      not readable
    held: names (order ids without their suffix) of the orders the worker holds; the server
    also takes these as keys.
    repair says where a repaired string was broken: 'outside' = only between or
    after the orders, so the answer itself is as written; 'inside' = this script
    rebalanced brackets within the answer, so its nesting is an interpretation.
    """
    def pack(d, how, repair=''):
        res = []
        for k, v in d.items():
            size = len(v) if isinstance(v, str) else len(json.dumps(v, ensure_ascii=False, separators=(',', ':')))
            if isinstance(v, str):  # an answer given as a JSON string
                try:
                    v = DEC.raw_decode(v.strip())[0]
                    res.append((k, v, size, 'raw_decode' if how == 'strict' else how, repair))
                except ValueError:
                    res.append((k, v, size, 'failed', ''))
            else:
                res.append((k, v, size, how, repair))
        return res

    if isinstance(raw, dict):
        return pack(raw, 'strict')
    raw = raw.strip() if isinstance(raw, str) else ''
    try:
        d = json.loads(raw)
        if isinstance(d, dict):
            return pack(d, 'strict')
    except ValueError:
        pass
    order_key = re.compile('"(' + OID + r')"\s*:\s*(?=[{\["])')
    try:
        d, end = DEC.raw_decode(raw)
        # text after an early closing bracket may hold more orders: then go order by order
        if isinstance(d, dict) and not order_key.search(raw, end):
            return pack(d, 'raw_decode')
    except ValueError:
        pass
    marks = [(m.group(1), m.start(), m.end()) for m in order_key.finditer(raw)]
    if not marks and held:
        short = re.compile('"(' + '|'.join(re.escape(x) for x in sorted(held, key=len, reverse=True)) + r')"\s*:\s*(?=\{)')
        marks = [(m.group(1), m.start(), m.end()) for m in short.finditer(raw)]
    # Order by order: find each '"<order id>":' and decode the value that follows.
    res, pos = [], 0
    for i, (key, start, vstart) in enumerate(marks):
        if start < pos:
            continue  # inside a value that was already decoded
        try:
            v, end = DEC.raw_decode(raw, vstart)
            res += pack({key: v}, 'repaired', 'outside')
            pos = end
            continue
        except ValueError:
            pass
        seg = raw[vstart:marks[i + 1][1] if i + 1 < len(marks) else len(raw)]
        for fixed in (_append_closers(seg), _close_brackets(seg)):
            try:
                v = DEC.raw_decode(fixed or '')[0]
                res.append((key, v, len(seg), 'repaired', 'inside'))
                break
            except ValueError:
                continue
        else:
            res.append((key, seg, len(seg), 'failed', ''))
        pos = vstart + 1
    if not marks:  # keys without the usual suffix
        try:
            d = DEC.raw_decode(_append_closers(raw) or '')[0]
            if isinstance(d, dict):
                return pack(d, 'repaired', 'outside')
        except ValueError:
            pass
    return res


# ------------------------------------------------------------ reading transcripts
def result_text(block):
    c = block.get('content')
    if isinstance(c, list):
        c = '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    # the client may append its own text after the server's reply: cut it off
    return re.split(r'(?m)^\s*(?:<system-reminder>|# MCP Server Instructions)', c or '', maxsplit=1)[0]


def read_session(path):
    """Models, tokens, and tool calls paired with their results.

    One API message is stored as several rows (one per content block) that repeat
    the same usage, so messages and tokens are counted once per message id. Tool
    calls and results also reappear in the client's request copies; those row types
    are skipped and every tool call and result is taken once per tool_use id.
    """
    msgs, calls, times, seen = {}, {}, [], set()
    every_model, memory = collections.Counter(), []
    bad = 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            if SKIP_ROW.match(line):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                bad += 1  # a snapshot may cut the last line
                continue
            att = r.get('attachment')
            if isinstance(att, dict) and att.get('type') == 'instructions':
                # the workspace's memory index: its length only, never its text
                memory += [len(x.get('content') or '') for x in att.get('files') or [] if isinstance(x, dict)
                           and re.split(r'[\\/]', str(x.get('path') or ''))[-1] == 'MEMORY.md']
            if r.get('type') not in ('assistant', 'user'):
                continue
            ts, m = r.get('timestamp') or '', r.get('message') or {}
            if ts:
                times.append(ts)
            content = m.get('content')
            if r['type'] == 'assistant':
                mid = m.get('id') or 'row%d' % n
                out = (m.get('usage') or {}).get('output_tokens') or 0
                every_model[m.get('model') or 'unknown'] += 1  # before messages are merged by id
                old = msgs.get(mid, (None, 0))
                msgs[mid] = (m.get('model') or 'unknown', max(out, old[1]))
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict):
                    continue
                kind = b.get('type') or ''
                # server_tool_use, mcp_tool_use and the like run outside the client's tool list;
                # their block type stays in the name, so that no allowed name covers them
                if (kind == 'tool_use' or kind.endswith('_tool_use')) and b.get('id') not in calls:
                    calls[b['id']] = {'id': b['id'], 'name': ('' if kind == 'tool_use' else kind + ':') + tool_name(b.get('name') or ''),
                                      'input': b.get('input') or {}, 'time': ts,
                                      'result': None, 'result_time': '', 'error': False}
                elif kind.endswith('tool_result') and b.get('tool_use_id') in calls and b['tool_use_id'] not in seen:
                    seen.add(b['tool_use_id'])
                    calls[b['tool_use_id']].update(result=result_text(b), result_time=ts, error=bool(b.get('is_error')))
    return {'models': collections.Counter(v[0] for v in msgs.values()),
            'every_model': every_model, 'memory_index_chars': memory,
            'output_tokens': sum(v[1] for v in msgs.values()),
            'calls': list(calls.values()), 'times': times, 'bad_lines': bad,
            'tools': collections.Counter(c['name'] for c in calls.values())}


def bundle_orders(text):
    """order id -> stage name. The heading names the stage only in mixed bundles."""
    titles = re.findall(r'^# 작업 묶음: (.+?)\s*$', text, re.M)
    res = {}
    for oid, stage in re.findall(r'^## 주문 (' + OID + r')(?: \((.+)\))?\s*$', text, re.M):
        res[oid] = stage or (titles[0] if titles and ', ' not in titles[0] else '')
    return res


def section(text, title):
    m = re.search(r'^## ' + title + r'\s*\n(.*?)(?=^#{1,2} |\Z)', text, re.M | re.S)
    return m.group(1) if m else ''


def read_outcome(text):
    """The server's verdict of one triz_submit call, as order ids only."""
    m = re.search(r'^답 (\d+)개를 기록했습니다', text, re.M)
    with_stage = r'^(?:- )?(' + OID + r') \(([^()]+)\)'
    return {'n_accepted': int(m.group(1)) if m else 0,
            'returned': dict(re.findall(with_stage + r'\s*$', section(text, '고칠 답'), re.M)),
            'failed': dict(re.findall(with_stage + r':', section(text, '실패로 기록한 주문'), re.M)),
            'not_used': set(re.findall(r'^- (' + OID + r'):', section(text, '쓰지 않은 답'), re.M)),
            # orders the server still wants from this worker: it has not recorded an answer to them
            'pending': {x for m in re.findall(r'^낼 order_id: (.+)$', text, re.M) for x in re.findall(OID, m)}}


def call_run(c):
    """The run a triz call belongs to: the run id it was given, else the one in the reply."""
    m = RUN_ID.fullmatch(str(c['input'].get('run_id') or '').strip())
    m = m or re.search(r'^run_id: (' + RUN_ID.pattern + ')', c['result'] or '', re.M) or RUN_ID.search(c['result'] or '')
    return RUN_ID.search(m.group(0)).group(0) if m else None


CLOSING = re.compile(r'원 아이디어 (\d+)개 → 고유 해법 (\d+)개(?: → 심층 연구 (\d+)개)?')


def order_sections(text):
    return re.findall(r'^## 주문 (' + OID + r')[^\n]*\n(.*?)(?=^#{1,2} |\Z)', text, re.M | re.S)


def helper_name(desc, calls):
    m = re.search(r'\b(sub-\d+)\b', desc or '')
    if m:
        return m.group(1)
    for c in calls:
        if re.fullmatch(r'[\w\-]{1,60}', str(c['input'].get('worker') or '')):
            return c['input']['worker']
    return 'unnamed'


# ---------------------------------------------------------------- derived counts
def lst(d, key):
    v = d.get(key) if isinstance(d, dict) else None
    return v if isinstance(v, list) else []


def dicts(d, key):
    return [x for x in lst(d, key) if isinstance(x, dict)]


def depth_of(res):
    """The depth as the answer states it; anything but a whole number is None ('1', 1.5, true)."""
    d = res.get('depth')
    return d if type(d) is int and d >= 0 else None


def rkey(rid):
    """'R12' and 'ENV-S1-R12' -> 'R12', 'R1-2' and 'R1.2' stay as they are"""
    m = re.search(r'R\d+(?:[-.]\d+)*$', str(rid))
    return m.group(0) if m else str(rid)


def build_summary(answers, stages, review_level=None, closing=None, offered=None):
    """Counts from confirmed acceptances only. answers: order id -> object.
    review_level: merge-review order -> level (1, 2, ...); closing: numbers of the run's closing
    line; offered: number of solution ids the server listed for the choice of solutions."""
    by = collections.defaultdict(list)
    for oid, a in answers.items():
        if isinstance(a, dict):
            by[stages.get(oid) or 'unknown'].append((oid, a))
    s = {}

    # problems: elements of 'problems' in the redefinition answers
    probs = [p for _, a in by[ST_REDEFINE] for p in dicts(a, 'problems')]
    # the server opens one resource order per problem it accepted or split off
    s['problems'] = {'total': len(probs), 'resource_analyses': len(by[ST_RESOURCE]), 'by_category': dict(collections.Counter(str(p.get('category')) for p in probs))}

    # resources: 'resource_catalog' elements by 'depth' (one catalog per problem)
    # scopes: problem_sets[].scopes[] by 'scope_level'; 'is_original' splits the given
    # problem set from the alternative ones; depth-2 citations use the same order's catalog
    depths, levels = collections.Counter(), collections.Counter()
    sets = orig_scopes = scopes = citing = unknown_ref = 0
    for _, a in by[ST_RESOURCE]:
        depth = {}
        for r in dicts(a, 'resource_catalog'):
            d = depth_of(r)
            depths[d] += 1
            depth[rkey(r.get('resource_id'))] = d
        for ps in dicts(a, 'problem_sets'):
            sets += 1
            for sc in dicts(ps, 'scopes'):
                scopes += 1
                orig_scopes += bool(ps.get('is_original'))
                levels[str(sc.get('scope_level'))] += 1
                cited = [rkey(x) for x in lst(sc, 'resource_ids')]
                unknown_ref += sum(c not in depth for c in cited)
                citing += any((depth.get(c) or 0) >= 2 for c in cited)
    s['resources'] = {'total': sum(depths.values()), 'depth_0': depths[0], 'depth_1': depths[1], 'depth_2': depths[2],
                      'deeper_or_missing_depth': sum(v for k, v in depths.items() if k not in (0, 1, 2))}
    s['scopes'] = {'problem_sets': sets, 'total': scopes, 'in_original_problem_set': orig_scopes,
                   'by_level': dict(levels), 'citing_depth_2_resource': citing,
                   'resource_references_not_in_catalog': unknown_ref,
                   # 'selected' of the scope choice; the original target is analysed in addition
                   'selected_for_analysis': sum(len(lst(a, 'selected')) for _, a in by[ST_PICK_SCOPE])}

    # local problems: 'local_problems' of each expansion answer (one answer per scope);
    # 'is_original_ifr' true = base problem/IFR pair, anything else = added pair.
    # trade-offs and paradoxes: lengths of 'trade_offs' and 'paradoxs' of each local problem
    per, base, tr, pa = {}, 0, 0, 0
    added_tr = added_pa = 0
    for oid, a in by[ST_EXPAND]:
        lps = dicts(a, 'local_problems')
        per[str(a.get('scope_id') or oid.split('~')[0])] = len(lps)
        for lp in lps:
            is_base = lp.get('is_original_ifr') is True
            base += is_base
            t, p = len(lst(lp, 'trade_offs')), len(lst(lp, 'paradoxs'))
            tr, pa = tr + t, pa + p
            if not is_base:
                added_tr, added_pa = added_tr + t, added_pa + p
    s['expansion'] = {'scopes_analysed': len(by[ST_EXPAND]), 'local_problems': sum(per.values()),
                      'local_problems_base': base, 'local_problems_added': sum(per.values()) - base,
                      'local_problems_per_scope': per,
                      'trade_offs': tr, 'paradoxes': pa,
                      'trade_offs_in_added_pairs': added_tr, 'paradoxes_in_added_pairs': added_pa,
                      'resource_mappings': sum(len(lst(a, 'resource_mappings')) for _, a in by[ST_EXPAND]),
                      'added_resources': sum(len(lst(a, 'added_resources')) for _, a in by[ST_EXPAND])}

    # function analysis: lengths of the named lists
    s['function_analysis'] = {k: sum(len(lst(a, k)) for _, a in by[ST_FUNCTION])
                              for k in ('components', 'function_edges', 'trimming_candidates')}
    s['contradiction_classification'] = {
        'technical': len(by[ST_TC]), 'physical': len(by[ST_PC]),
        'separation_selections': sum(len(lst(a, 'selections')) for _, a in by[ST_PC])}

    # raw ideas: one element of the stage's list field (see IDEATION) = one idea
    # an element without a text is no idea: the server leaves it out of its list and its count
    raw = {st: sum(bool(str(x.get('idea') or '').strip()) for _, a in by[st] for x in dicts(a, f)) for st, f in IDEATION.items()}
    s['raw_ideas'] = {'by_stage': raw, 'total': sum(raw.values()),
                      'elements_without_text': sum(len(dicts(a, f)) for st, f in IDEATION.items() for _, a in by[st]) - sum(raw.values())}

    # merging happens in steps that share one stage name; the order id tells them apart:
    #  group-*  raw idea refs (U..) -> groups[] with variants[]; each variant is one entry (E..)
    #  review-* entries -> families[]: 'lead' + 'same' (duplicates) + 'options' (versions)
    grp = [(o, a) for o, a in by[ST_MERGE] if 'groups' in a]
    rev = [(o, a) for o, a in by[ST_MERGE] if 'families' in a]
    refs = [str(r) for _, a in grp for g in dicts(a, 'groups') for v in dicts(g, 'variants') for r in lst(v, 'refs')]
    # a second level merges the families of the first once more, so only the last level counts
    level = {o: (review_level or {}).get(o) or 1 for o, _ in rev}
    last = max(level.values(), default=0)
    fams = [f for o, a in rev if level[o] == last for f in dicts(a, 'families')]
    entries = sum(len(lst(g, 'variants')) for _, a in grp for g in dicts(a, 'groups'))
    opts = sum(len(lst(f, 'options')) for f in fams)
    s['merging'] = {
        'grouping_orders': len(grp), 'groups': sum(len(lst(a, 'groups')) for _, a in grp),
        'group_variants_entries': entries,
        'raw_ideas_referenced': len(set(refs)), 'raw_ideas_referenced_twice_or_more':
            sum(n > 1 for n in collections.Counter(refs).values()),
        'excluded': sum(len(lst(a, 'excluded')) for _, a in grp),
        'unassigned': sum(len(lst(a, 'unassigned')) for _, a in grp),
        'review_orders': len(rev), 'review_levels': last,
        'families_per_level': {str(n): sum(len(dicts(a, 'families')) for o, a in rev if level[o] == n) for n in range(1, last + 1)},
        # three counts that are not the same thing; each has its own name
        'families_final_level': len(fams) if rev else None,
        'closing_line_unique_solutions': (closing or {}).get('unique_solutions'),
        'ids_offered_for_selection': offered,
        # None until a review answer exists; a family = one unique solution,
        # its versions = the lead plus 'options'. Same value as families_final_level
        'unique_solutions': len(fams) if rev else None,
        'versions': len(fams) + opts if rev else None,
        'entries_judged_same': sum(len(lst(f, 'same')) for f in fams) if rev else None,
        'other_merge_orders': sorted(o for o, a in by[ST_MERGE] if 'groups' not in a and 'families' not in a)}

    # solution ids chosen for the later research stages
    s['solutions_selected_for_research'] = sum(len(lst(a, 'selected')) for _, a in by[ST_PICK_SOLUTION])
    # later stages: one answer per unique solution; list fields as named
    reviews = [c for _, a in by[ST_REVIEW] for c in dicts(a, 'child_results')]
    s['later_stages'] = {
        'other_field_orders': len(by[ST_FOS]), 'other_field_cases': sum(len(lst(a, 'candidates')) for _, a in by[ST_FOS]),
        'other_field_child_orders': len(by[ST_FOS_CHILD]),
        'effect_orders': len(by[ST_EFFECT]), 'effects_applied': sum(len(lst(a, 'effects')) for _, a in by[ST_EFFECT]),
        'research_orders': len(by[ST_RESEARCH]), 'researched_versions': sum(len(lst(a, 'child_research')) for _, a in by[ST_RESEARCH]),
        'review_orders': len(by[ST_REVIEW]), 'reviewed_versions': len(reviews),
        'review_status': dict(collections.Counter(str((c.get('simulation_review') or {}).get('status'))
                                                  if isinstance(c.get('simulation_review'), dict) else 'missing' for c in reviews)),
        'key_solutions': sum(len(lst(a, 'key_solutions')) for _, a in by[ST_SUMMARY]),
        'high_value_ideas': sum(len(lst(a, 'high_value_ideas')) for _, a in by[ST_SUMMARY]),
        'patent_directions': sum(len(lst(a, 'patent_opportunities')) for _, a in by[ST_PATENT])}

    # every stage, including ones this script does not know: number of accepted
    # answers and the summed length of each top-level list field
    s['all_stages'] = {}
    for st in by:
        if by[st]:
            tot = collections.Counter()
            for _, a in by[st]:
                for k, v in a.items():
                    if isinstance(v, list):
                        tot[k] += len(v)
            s['all_stages'][st] = {'answers': len(by[st]), 'list_items': dict(tot)}
    return s


def added_pairs(scope, problems):
    """[(row id as the server writes it in order ids, is original pair)] of one expansion answer."""
    res = []
    for n, lp in enumerate(problems):
        m = re.search(r'IFR(\d+)$', str(lp.get('local_problem_id', '')))
        res.append(('%s-IFR%d' % (scope, int(m.group(1)) if m else n), lp.get('is_original_ifr') is True))
    return res


def check_pairs(answers, stages, listed_scopes):
    """B and D: one original pair per scope, nothing added, no scope missing, no id twice."""
    per, ids, bad = {}, collections.Counter(), []
    for oid, a in answers.items():
        if stages.get(oid) != ST_EXPAND or not isinstance(a, dict):
            continue
        label = oid.split('~')[0]
        if str(a.get('scope_id') or label) != label:
            bad.append('%s: the answer names scope %s' % (label, a.get('scope_id')))
        lps = dicts(a, 'local_problems')
        if label in per:
            bad.append('%s: two accepted answers' % label)
        per[label] = added_pairs(label, lps)
        ids.update(str(lp.get('local_problem_id')) for lp in lps)
    picked = {str(x) for o, a in answers.items() if stages.get(o) == ST_PICK_SCOPE for x in lst(a, 'selected')}
    issued = {o.split('~')[0] for o, st in stages.items() if st == ST_EXPAND}
    missing = sorted((picked | issued | set(listed_scopes)) - set(per))
    bad += ['%s: no accepted answer' % x for x in missing]
    bad += ['local problem id %s used %d times' % (k, n) for k, n in sorted(ids.items()) if n > 1]
    for label, rows in sorted(per.items()):
        orig = sum(o for _, o in rows)
        if orig != 1:
            bad.append('%s: %d original pairs' % (label, orig))
        if len(rows) - orig:
            bad.append('%s: %d added pairs (%s)' % (label, len(rows) - orig, ' '.join(r for r, o in rows if not o)))
    added = {r for rows in per.values() for r, o in rows if not o}
    # work orders that rest on an added pair, whatever the scope's own rows say
    down = sorted(o for o in stages if (m := re.match(r'S\d+-IFR\d+', o)) and (m.group(0) in added or not m.group(0).endswith('IFR0')))
    return per, missing, bad, added, down


def check_resources(answers, stages):
    """C and D: whole-number depths up to 1, existing parents, no reference to a missing
    resource, and a full set of scopes in every resource-and-scope answer."""
    bad, deep = [], 0
    issued = {o for o, st in stages.items() if st == ST_RESOURCE}
    bad += ['%s: no accepted answer' % o.split('~')[0] for o in sorted(issued - set(answers))]
    for oid in sorted(issued & set(answers)):
        a, name = answers[oid] if isinstance(answers[oid], dict) else {}, oid.split('~')[0]
        cat = dicts(a, 'resource_catalog')
        if not cat:
            bad.append('%s: empty resource list' % name)
        ids = collections.Counter(str(r.get('resource_id')) for r in cat)
        bad += ['%s: resource id %s used %d times' % (name, k, n) for k, n in ids.items() if n > 1]
        depth = {str(r.get('resource_id')): depth_of(r) for r in cat}
        for r in cat:
            rid, d, parent = str(r.get('resource_id')), depth_of(r), str(r.get('parent_id') or '')
            if d is None:
                bad.append('%s: %s has no whole-number depth' % (name, rid))
                continue
            deep += d > 1
            if d > 1:
                bad.append('%s: %s has depth %d' % (name, rid, d))
            if d == 0 and parent:
                bad.append('%s: %s has depth 0 and a parent' % (name, rid))
            if d > 0 and parent not in depth:
                bad.append('%s: parent of %s does not exist' % (name, rid))
            elif d > 0 and depth[parent] != d - 1:
                bad.append('%s: %s is not one level below its parent' % (name, rid))
        sets = dicts(a, 'problem_sets')
        if not any(ps.get('is_original') is True for ps in sets):
            bad.append('%s: no original problem set' % name)
        for n, ps in enumerate(sets, 1):
            scopes = dicts(ps, 'scopes')
            if not any(sc.get('scope_level') == 'TARGET' for sc in scopes):
                bad.append('%s: problem set %s has no target scope' % (name, ps.get('set_id') or n))
            for sc in scopes:
                refs = [str(x) for x in lst(sc, 'resource_ids')]
                if not refs:
                    bad.append('%s: a scope of problem set %s names no resource' % (name, ps.get('set_id') or n))
                for x in refs:
                    if x not in depth and rkey(x) not in depth:
                        bad.append('%s: a scope refers to missing resource %s' % (name, x))
    return bad, deep


def build_compliance(cond, summary, answers, stages, helpers, listed_scopes=()):
    per, missing, pair_bad, added, down = check_pairs(answers, stages, listed_scopes)
    res_bad, deep = check_resources(answers, stages)
    multi = {k: len(v) for k, v in per.items() if len(v) > 1}
    d2 = summary['resources']['depth_2']
    need_d2, need_ifr = cond in 'CD', cond in 'BD'
    if down and need_ifr:
        pair_bad.append('%d orders rest on added pairs' % len(down))
    have_res = any(stages.get(o) == ST_RESOURCE for o in stages)
    have_exp = any(stages.get(o) == ST_EXPAND for o in stages)

    def verdict(applies, seen, ok):
        return 'not applicable' if not applies else ('no data yet' if not seen else ('pass' if ok else 'violation'))
    outside = collections.defaultdict(dict)
    for h in helpers:
        for t, n in h['tools'].items():
            if t not in ALLOWED_HELPER_TOOLS:
                outside[t][h['name']] = n
    return {
        'condition': cond,
        'depth_2_off': {'required': need_d2, 'depth_2_resources': d2, 'deeper_or_missing_depth': summary['resources']['deeper_or_missing_depth'],
                        'resources_deeper_than_1': deep, 'scopes_citing_depth_2_resource': summary['scopes']['citing_depth_2_resource'],
                        # under A and B the same list is for information: no limit applies there
                        'problems': res_bad if need_d2 else [x for x in res_bad if not re.search(r'has depth \d+$', x)],
                        'verdict': verdict(need_d2, have_res, not res_bad)},
        'one_local_problem_per_scope': {'required': need_ifr, 'scopes_analysed': len(per), 'missing_scopes': missing,
                                        'scopes_with_more_than_one': len(multi), 'which': multi,
                                        'original_pairs': {k: sum(o for _, o in v) for k, v in sorted(per.items())},
                                        'added_pairs': sorted(added), 'orders_spent_on_added_pairs': len(down), 'orders_on_added_pairs': down,
                                        'problems': pair_bad if need_ifr else [], 'verdict': verdict(need_ifr, have_exp, not pair_bad)},
        'helper_tools': {'allowed': sorted(ALLOWED_HELPER_TOOLS), 'outside_allowed': {k: v for k, v in outside.items()},
                         'verdict': 'pass' if not outside else 'violation'}}


def check_input(solve_input, path, question):
    """Was triz_solve given the evaluation input? 'fixed' holds the constraints."""
    if not path:
        return {'verdict': 'no input file'}
    with open(path, encoding='utf-8-sig') as f:
        ref = json.load(f)
    q, c = (solve_input.get('question') or ''), (solve_input.get('constraints') or '')
    rq, rc = ref.get('question') or '', ref.get('fixed') or ''
    code_ok = str(ref.get('code', '')).replace('-', '') == question.replace('-', '')
    return {'input_code_matches_question': code_ok, 'question_identical': q == rq,
            'constraints_expected': bool(rc), 'constraints_identical': c == rc,
            'verdict': 'pass' if code_ok and q == rq and c == rc else 'violation'}


def check_settings(solve_input, n_solve):
    """The first solve call: standard depth, no lane, helpers on, a fresh start."""
    bad = []
    if solve_input.get('profile') != 'standard':
        bad.append('profile is %s' % (solve_input.get('profile') or 'not given'))
    if solve_input.get('lane'):
        bad.append('lane is given')
    for k in ('subagents', 'restart'):
        if solve_input.get(k) is not True:
            bad.append('%s is not true' % k)
    if n_solve != 1:
        bad.append('%d solve calls' % n_solve)
    return {'problems': bad, 'verdict': 'pass' if not bad else 'violation'}


def as_object(v):
    if isinstance(v, str):
        try:
            return DEC.raw_decode(v.strip())[0]
        except ValueError:
            pass
    return v


def canon(v):
    """== would treat 1, 1.0 and true alike; compare the canonical text instead."""
    return json.dumps(as_object(v), ensure_ascii=False, sort_keys=True)


def difference(want, got):
    """Where a replayed answer differs: field names, and local problems that were added or lost."""
    want, got = as_object(want), as_object(got)
    if not isinstance(want, dict) or not isinstance(got, dict):
        return {'fields': ['(not an object)']}
    d = {'fields': sorted(k for k in set(want) | set(got) if canon(want.get(k)) != canon(got.get(k)))}
    if 'local_problems' in d['fields']:
        a, b = ([canon(x) for x in dicts(v, 'local_problems')] for v in (want, got))
        d['listed_local_problems_kept'] = all(x in b for x in a)
        d['local_problems'] = '%d listed, %d submitted' % (len(a), len(b))
    return d


def read_replay(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def check_replay(ref, answers, stages, parse_of):
    """Compare accepted answers with the replay entries of the same stage and label, one to one."""
    rows, seen = [], collections.Counter()
    for e in ref.get('entries') or []:
        key = (e.get('stage'), e.get('label'))
        seen[key] += 1
        ids = sorted(o for o in answers if stages.get(o) == key[0] and o.split('~')[0] == key[1])
        want = canon(e.get('answer'))
        same = [o for o in ids if canon(answers[o]) == want]
        row = {'stage': key[0], 'label': key[1], 'order_ids': ids, 'identical': len(ids) == 1 == len(same) and seen[key] == 1}
        if ids:
            row['parse'] = [parse_of.get(o, '') for o in ids]
        if not ids:
            row['reason'] = 'no accepted answer for this stage and label'
        elif seen[key] > 1:
            row['reason'] = 'listed twice'
        elif len(ids) > 1:
            row['reason'] = 'more than one accepted answer for this stage and label'
        elif not same:
            row['reason'] = 'content differs'
            row['difference'] = difference(e.get('answer'), answers[ids[0]])
        rows.append(row)
    listed = {st for st, _ in seen}
    extra = sorted(o for o, st in stages.items() if st in listed and (st, o.split('~')[0]) not in seen)
    return {'source_run': ref.get('source_run'), 'source_condition': ref.get('source_condition'), 'kind': ref.get('kind'),
            'question': ref.get('question'), 'stages': sorted(listed),
            'entries': rows, 'identical': sum(r['identical'] for r in rows), 'compared': len(rows),
            'orders_of_replayed_stages_outside_list': extra,
            'verdict': 'pass' if rows and all(r['identical'] for r in rows) and not extra else 'violation'}


def model_roles(main, helpers, history, listed, answers, stages, registered):
    """Model rule by role. The lead and every helper that writes answers of its own: the expected
    model only. A replay worker may be on REPLAY_MODEL when it only transcribed: first helper of
    the run, registered agent type, only next and submit, and its accepted orders are the replay
    list, one to one. listed: (stage, label) -> canonical answer, or {} without a list."""
    def models(h):
        return {m for m in h['every_model'] if m != NOT_A_MODEL}
    rows, bad = [], []
    other = models(main) - {EXPECTED_MODEL}
    if other:
        bad.append('lead on %s' % ' '.join(sorted(other)))
    first = min((h for h in helpers if h['times']), key=lambda h: h['times'][0], default=None)
    for h in helpers:
        mine = [r for r in history if r[2] == h['name']]
        got = [r[0] for r in mine if r[4] == 'accepted']
        key = lambda o: (stages.get(o), o.split('~')[0])
        inside = [o for o in got if key(o) in listed]
        same = [o for o in inside if canon(answers.get(o)) == listed[key(o)]]
        outside = [o for o in got if key(o) not in listed]
        tried = {r[0] for r in mine if r[0] != 'unknown' and (r[1], r[0].split('~')[0]) not in listed}
        unreadable = sum(r[0] == 'unknown' for r in mine)
        replayer = h['agent_type'] == registered if registered else h['agent_type'].startswith(REPLAY_AGENT)
        role = 'generate' if not replayer else 'both' if outside or tried else 'replay'
        row = {'name': h['name'], 'agent_type': h['agent_type'], 'models': sorted(models(h)), 'role': role,
               'accepted_inside_list': len(inside) if replayer else 0, 'identical_to_list': len(same) if replayer else 0,
               'accepted_outside_list': len(outside) if replayer else len(got)}
        rows.append(row)
        if h['agent_type'].startswith(REPLAY_AGENT) and not replayer:
            bad.append('%s: replay agent type is not the registered one' % h['name'])
        if models(h) <= {EXPECTED_MODEL}:
            continue
        why = []
        if models(h) != {REPLAY_MODEL}:
            why.append('model is neither the expected one nor the transcription model')
        if not replayer or not registered:
            why.append('not the registered replay agent type')
        if h is not first or h['round'] not in (1, None):
            why.append('not the first helper')
        if set(h['tools']) - REPLAY_TOOLS:
            why.append('tools other than next and submit')
        if not listed:
            why.append('no replay list')
        elif len(got) != len(listed) or len(same) != len(listed) or {key(o) for o in same} != set(listed):
            why.append('accepted orders are not the replay list (%d of %d identical, %d accepted)' % (len(same), len(listed), len(got)))
        if tried or unreadable:
            why.append('%d orders outside the list submitted' % (len(tried) + unreadable))
        if why:
            row['why_not_allowed'] = why
            bad.append('%s on %s: %s' % (h['name'], ' '.join(row['models']), '; '.join(why)))
        else:
            row['transcription_only'] = True
    return {'lead_models': sorted(models(main)), 'registered_replay_agent': registered, 'helpers': rows,
            'problems': bad, 'verdict': 'pass' if not bad else 'violation'}


# ------------------------------------------------------------------------ main
def write_json(path, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def write_csv(path, header, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def in_later_order(row, sent, stages, issued, texts, blocks):
    """Whether a grouping order the server issued after this submission lists the answer's ideas:
    every one with its whole text, and none that another order's answer holds as well."""
    plain = lambda v: re.sub(r'[\W_]+', '', str(v or ''))
    ideas = lambda r: [plain(x.get('idea')) for x in dicts(as_object(r['val']), IDEATION[stages[r['oid']]])] if stages.get(r['oid']) in IDEATION and r['how'] != 'failed' else []
    mine = [x for x in ideas(row) if x]
    if not mine:
        return False
    if any(x in mine for b in blocks for r in b['rows'] if r['oid'] != row['oid'] for x in ideas(r)):
        return False
    return any(all(x in plain(t) for x in mine) for o, t in texts.items() if stages.get(o) == ST_MERGE and issued.get(o, '') > sent)


def settle(subs, stages, holders, issued, texts):
    """Outcome of every submitted answer. Only what the server confirmed is 'accepted'.

    The reply gives the number of answers it recorded, the ones it returned, and the orders it
    still wants ('낼 order_id'). When the number differs from what this script read, an order
    still wanted was not recorded. What is left counts as confirmed when its number equals the
    server's. An order is also confirmed when a later reply says that it already had the answer,
    or when a grouping order issued later lists every idea of the answer (in_later_order).
    -> history rows [order, stage, helper, time, outcome, chars, parse, repair, confirmed by],
       {order: accepted answer}, {order: unconfirmed answer}, mismatched calls, orders whose
       accepted text is not certain (two different texts could be the recorded one)"""
    blocks, mismatched = [], []
    for ts, who, c in subs:
        res = read_outcome(c['result'] or '')
        for group in ('returned', 'failed'):
            for oid, st in res[group].items():
                stages[oid] = stages.get(oid) or st
        rows = []
        for key, val, size, how, repair in parse_answers(c['input'].get('answers'), {o.split('~')[0] for o in holders[who]}):
            oid = key
            if key not in stages:  # the server also accepts an id without its suffix
                near = [o for o in holders[who] if o.split('~')[0] == key]
                if len(near) == 1:
                    oid = near[0]
            if c['result'] is None:
                outcome = 'no_result'      # the snapshot ends before the reply
            elif c['error']:
                outcome = 'error'
            elif oid in res['failed']:
                outcome = 'failed'         # the server gave up on the order
            elif oid in res['returned']:
                outcome = 'returned'
            elif oid in res['not_used']:
                outcome = 'not_used'       # already answered before
            elif oid not in stages:
                outcome = 'unknown_order'
            else:
                outcome = 'accepted'
            rows.append({'oid': oid, 'val': val, 'size': size, 'how': how, 'outcome': outcome, 'repair': repair, 'by': ''})
        found = {r['oid'] for r in rows}
        for group, label in ((res['returned'], 'returned'), (res['failed'], 'failed'), (res['not_used'], 'not_used')):
            rows += [{'oid': o, 'val': None, 'size': 0, 'how': 'failed', 'outcome': label, 'repair': 'order not found in the text', 'by': ''}
                     for o in sorted(group) if o not in found]
        if not rows:  # nothing readable and no order named by the server
            rows = [{'oid': 'unknown', 'val': None, 'size': 0, 'how': 'failed', 'repair': 'no order found in the text', 'by': '',
                     'outcome': 'no_result' if c['result'] is None else 'error' if c['error'] else 'unknown_order'}]
        b = {'time': ts, 'who': who, 'rows': rows, 'n': res['n_accepted'], 'answered': c['result'] is not None and not c['error']}
        blocks.append(b)
        took = [r for r in rows if r['outcome'] == 'accepted']
        here = len({r['oid'] for r in took})
        if b['answered'] and here != b['n']:
            mismatched.append({'time': ts, 'helper': who, 'accepted_by_server': b['n'], 'accepted_here': here})
            for r in took:
                if here > b['n'] and (b['n'] == 0 or r['oid'] in res['pending']):
                    r['outcome'] = 'not_recognised'
                elif here > b['n']:
                    r['outcome'], r['by'] = 'accepted_unconfirmed', ''
            b['open'] = here > b['n'] > 0
        for r in rows:
            if r['outcome'] == 'accepted':
                r['by'] = 'reply'

    def close(b, by):
        left = [r for r in b['rows'] if r['outcome'] == 'accepted_unconfirmed']
        if b.get('open') and left and len({r['oid'] for r in left}) == b['n'] - len({r['oid'] for r in b['rows'] if r['outcome'] == 'accepted'}):
            for r in left:
                r['outcome'], r['by'] = 'accepted', by

    for b in blocks:
        close(b, 'orders still wanted')
    # later evidence: an order taken or returned in a later call was not recorded in this one
    for i, b in enumerate(blocks):
        for r in b['rows']:
            if r['outcome'] == 'accepted_unconfirmed' and any(x['oid'] == r['oid'] and x['outcome'] in ('accepted', 'returned', 'failed')
                                                              for d in blocks[i + 1:] for x in d['rows']):
                r['outcome'] = 'not_recognised'
        close(b, 'taken later')
    uncertain = set()
    for i, b in enumerate(blocks):
        for r in b['rows']:
            if r['outcome'] != 'not_used':
                continue
            past = [x for d in blocks[:i] for x in d['rows'] if x['oid'] == r['oid']]
            if any(x['outcome'] in ('accepted', 'failed') for x in past):
                continue
            cand = [x for x in past if x['outcome'] in ('error', 'no_result', 'accepted_unconfirmed') and x['how'] != 'failed']
            if cand:
                cand[-1]['outcome'], cand[-1]['by'] = 'accepted', 'later reply'
                if len({canon(x['val']) for x in cand}) > 1:
                    uncertain.add(r['oid'])
    for i, b in enumerate(blocks):
        for r in b['rows']:
            if r['outcome'] not in ('accepted_unconfirmed', 'no_result') or r['oid'] not in stages:
                continue
            if any(x['oid'] == r['oid'] and x['outcome'] in ('accepted', 'failed') for d in blocks for x in d['rows']):
                continue
            if in_later_order(r, b['time'], stages, issued, texts, blocks):
                r['outcome'], r['by'] = 'accepted', 'later order'
        if b.get('open') and len({r['oid'] for r in b['rows'] if r['outcome'] == 'accepted'}) == b['n']:
            for r in b['rows']:  # the server recorded n answers of this call, and these are found
                if r['outcome'] == 'accepted_unconfirmed':
                    r['outcome'] = 'not_recognised'
    history, answers, loose = [], {}, {}
    for b in blocks:
        for r in b['rows']:
            history.append([r['oid'], stages.get(r['oid'], ''), b['who'], b['time'], r['outcome'], r['size'], r['how'], r['repair'], r['by']])
            val = r['val'] if r['how'] != 'failed' else {'_unparsed_text': r['val']}
            if r['outcome'] == 'accepted':
                if sum(x['oid'] == r['oid'] and x['outcome'] == 'accepted' for x in b['rows']) > 1 and r['oid'] in answers and canon(answers[r['oid']]) != canon(val):
                    uncertain.add(r['oid'])
                answers[r['oid']] = val
            elif r['outcome'] == 'accepted_unconfirmed':
                loose[r['oid']] = val
    return history, answers, {o: v for o, v in loose.items() if o not in answers}, mismatched, uncertain


def order_rows(history, stages, issued):
    attempts = collections.defaultdict(list)
    for row in history:
        attempts[row[0]].append(row)
    orders = []
    for oid in sorted(set(stages) | (set(attempts) - {'unknown'}), key=lambda o: (issued.get(o, '9'), o)):
        tries = attempts.get(oid, [])
        acc = [r for r in tries if r[4] == 'accepted'] or [r for r in tries if r[4] == 'accepted_unconfirmed']
        real = [r for r in tries if r[4] != 'not_used']
        last = acc[-1] if acc else (real[-1] if real else None)
        orders.append([oid, stages.get(oid, ''), last[2] if last else '', last[3] if last else '',
                       last[4] if last else 'not_answered', last[5] if last else 0,
                       sum(r[4] == 'returned' for r in tries), issued.get(oid, ''), last[8] if last else ''])
    return orders, attempts


HISTORY_COLUMNS = ['order_id', 'stage', 'helper', 'submitted_at', 'outcome', 'answer_chars', 'parse', 'repair', 'confirmed_by']


def collect(src, out, question, condition, repeat=1, status_file=None, report_file=None,
            input_file=None, replay_file=None, attempt=1, replay_agent=None, nest=False):
    clean = Cleaner()
    main = read_session(os.path.join(src, 'main.jsonl'))
    notes = []

    # -- leading session: solve input, spawn rounds
    solves = [c for c in main['calls'] if c['name'].endswith('triz_solve')]
    solve = solves[0] if solves else None
    sin = solve['input'] if solve else {}
    run_id = call_run(solve) if solve else None
    if not run_id:  # first run id the server gave back, else the one asked for
        run_id = next((r for c in main['calls'] if 'triz_' in c['name'] for r in [call_run(c)] if r), None)
    rounds, spawn_round, fresh = [], {}, True
    for c in main['calls']:
        if c['name'] in ('Agent', 'Task'):
            if fresh:
                rounds.append({'round': len(rounds) + 1, 'time': c['time'], 'helpers': 0})
                fresh = False
            rounds[-1]['helpers'] += 1
            spawn_round[c['id']] = len(rounds)
        elif 'triz_' in c['name']:
            fresh = True

    # -- helpers
    helpers = []
    for p in sorted(glob.glob(os.path.join(glob.escape(src), 'subagents', 'agent-*.jsonl'))):
        s = read_session(p)
        try:
            with open(p[:-6] + '.meta.json', encoding='utf-8') as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}
        s.update(name=helper_name(meta.get('description'), s['calls']), agent_type=meta.get('agentType') or 'unknown',
                 round=spawn_round.get(meta.get('toolUseId')), finished=bool(meta.get('finished')))
        helpers.append(s)
    helpers.sort(key=lambda h: (h['round'] or 0, int(re.sub(r'\D', '', h['name']) or 0), h['times'][:1]))
    names = collections.Counter()
    for h in helpers:  # two helpers under one name are kept apart
        names[h['name']] += 1
        if names[h['name']] > 1:
            h['name'] += '#%d' % names[h['name']]

    # -- split the triz calls by run. Lookups carry no run id and change nothing on the server.
    BOUND = ('triz_solve', 'triz_next', 'triz_submit')
    everyone = [dict(main, name='lead')] + helpers
    by_run = collections.defaultdict(list)
    for h in everyone:
        for c in h['calls']:
            if c['name'].endswith(BOUND):
                r = call_run(c)
                # a call that never got through (no run id anywhere) is kept with this run only when
                # it cannot carry an answer; a submission without a run id belongs to no known run
                if not r and not c['name'].endswith('triz_submit'):
                    r = run_id
                by_run[r or 'no run id'].append((h['name'], c))
                said = re.search(r'^run_id: (' + RUN_ID.pattern + ')', c['result'] or '', re.M)
                if r and said and said.group(1) != r:
                    by_run[said.group(1)].append((h['name'], dict(c, name='reply', input={})))

    def gather(calls):
        stages, issued, holders, texts = {}, {}, collections.defaultdict(set), {}
        for who, c in calls:
            for oid, st in bundle_orders(c['result'] or '').items():
                stages[oid] = stages.get(oid) or st
                issued[oid] = min(issued.get(oid, c['result_time']), c['result_time'])
                holders[who].add(oid)
            for oid, text in order_sections(c['result'] or ''):
                if len(text) > len(texts.get(oid, '')):
                    texts[oid] = text
        subs = sorted(((c['time'], who, c) for who, c in calls if c['name'].endswith('triz_submit')), key=lambda x: x[:2])
        return stages, issued, subs, texts, settle(subs, stages, holders, issued, texts)

    stages, issued, subs, texts, (history, answers, loose, mismatched, uncertain) = gather(by_run.get(run_id, []))
    other_runs, other_history = {}, {}
    for r in sorted(set(by_run) - {run_id}):
        st, _, sb, _, (hh, aa, *_x) = gather(by_run[r])
        other_runs[r] = {'calls': len(by_run[r]), 'submit_calls': len(sb), 'answers_accepted': len(aa)}
        if hh:
            other_history[r] = hh

    def safe(rows, known):
        return [[clean.text(r[0]) if r[0] in known else 'unknown'] + r[1:] for r in rows]
    bad_parse = [{'order_id': clean.text(r[0]) if r[0] in stages else 'unknown', 'helper': r[2], 'time': r[3], 'outcome': r[4], 'parse': r[6], 'repair': r[7]}
                 for r in history if r[6] == 'failed' or r[7] == 'inside']
    history = safe(history, stages)
    orders, attempts = order_rows(history, stages, issued)
    final = {o[0]: o[4] for o in orders}

    # -- completion: the server's own completion reply of this run, and nothing left open
    done_calls = [c for _, c in by_run.get(run_id, []) if re.search(r'^# 완료', c['result'] or '', re.M)]
    closing = None
    for c in done_calls:
        m = CLOSING.search(c['result'])
        if m:
            closing = {'raw_ideas': int(m[1]), 'unique_solutions': int(m[2]), 'researched': int(m[3]) if m[3] else None}
    still_open = {o: v for o, v in final.items() if v not in ('accepted', 'failed')}
    # a lost reply does no harm once every answer of the call was found in a later order
    proven = {(r[2], r[3]) for r in history if r[4] == 'accepted' and r[8] in ('later order', 'later reply')} - {(r[2], r[3]) for r in history if r[4] == 'no_result'}
    unanswered = sum(c['result'] is None and (who, ts) not in proven for ts, who, c in subs)
    lost = sum(r[0] == 'unknown' and r[4] in ('no_result', 'error') for r in history)
    why = []
    if not done_calls:
        why.append('no completion response from the server')
    if still_open:
        why.append('%d orders not settled' % len(still_open))
    if unanswered:
        why.append('%d submissions without a reply' % unanswered)
    if lost:
        why.append('%d unreadable submissions without a reply' % lost)
    if other_runs:
        why.append('calls of another run or without a run id: %s' % ', '.join(sorted(other_runs)))
    completion = {'server_completion_response': bool(done_calls), 'closing_line': closing, 'orders_not_settled': still_open,
                  'submissions_without_reply': unanswered, 'one_run_id': not other_runs, 'complete': not why, 'why_not': why}

    # -- analysis
    replay, listed, ref = None, {}, None
    if replay_file:
        ref = read_replay(replay_file)
        listed = {(e.get('stage'), e.get('label')): canon(e.get('answer')) for e in ref.get('entries') or []}
        how_of = {r[0]: r[6] for r in history if r[4] == 'accepted'}
        replay = check_replay(ref, answers, stages, how_of)  # before anything is cleaned
        if ref.get('question') and str(ref['question']).replace('-', '') != question.replace('-', ''):
            replay.update(verdict='violation', question_differs=True)
    roles = model_roles(main, helpers, history, listed, answers, stages, replay_agent)
    answers = {o: clean.value(a) for o, a in answers.items()}
    level, offered = {}, None
    for oid, st in stages.items():
        if st == ST_MERGE and isinstance(answers.get(oid), dict) and 'families' in answers[oid]:
            # entries of a later level carry the principle an earlier review wrote
            level[oid] = 2 if re.search(r'^(?:  |- \{ref: [^\n]*, )principle: ', texts.get(oid, ''), re.M) else 1
        if st == ST_PICK_SOLUTION:
            offered = (offered or 0) + len(re.findall(r'^- \{?unique_id: ', texts.get(oid, ''), re.M))
    summary = build_summary(answers, stages, level, closing, offered)
    summary['raw_ideas']['closing_line'] = (closing or {}).get('raw_ideas')
    compliance = build_compliance(condition, summary, answers, stages, helpers,
                                  [e.get('label') for e in (ref or {}).get('entries') or [] if e.get('stage') == ST_EXPAND])
    if not input_file:  # default: <code>_input.json beside the sessions folder
        guess = os.path.join(src, '..', '..', question.replace('-', '') + '_input.json')
        input_file = guess if os.path.isfile(guess) else None
    compliance['input'] = check_input(sin, input_file, question)
    compliance['settings'] = check_settings(sin, len(solves))
    compliance['models'] = roles
    compliance['completion'] = {**completion, 'verdict': 'pass' if completion['complete'] else 'violation'}
    if replay:
        compliance['replay'] = clean.value(replay)

    # -- run.json
    role_of = {r['name']: r for r in roles['helpers']}
    per_helper = []
    for h in helpers:
        mine = [r for r in history if r[2] == h['name']]
        x = role_of[h['name']]
        per_helper.append({
            'name': h['name'], 'agent_type': h['agent_type'], 'role': x['role'], 'round': h['round'], 'finished': h['finished'],
            'started_at': min(h['times'], default=None), 'ended_at': max(h['times'], default=None),
            'messages_by_model': dict(h['models']), 'output_tokens': h['output_tokens'], 'tools': dict(h['tools']),
            'answers_accepted': sum(r[4] == 'accepted' for r in mine), 'answers_returned': sum(r[4] == 'returned' for r in mine),
            'accepted_inside_replay_list': x['accepted_inside_list'], 'accepted_outside_replay_list': x['accepted_outside_list'],
            'memory_index_in_context': bool(h['memory_index_chars']), 'memory_index_chars': max(h['memory_index_chars'], default=0)})
    mem = [h['memory_index_chars'] for h in per_helper]
    all_models = collections.Counter(main['models'])
    all_tools = collections.Counter(main['tools'])
    for h in helpers:
        all_models.update(h['models'])
        all_tools.update(h['tools'])
    times = main['times'] + [t for h in helpers for t in h['times']]
    hist_n = collections.Counter(r[4] for r in history)
    parse_n = collections.Counter(r[6] for r in history)
    final_n = collections.Counter(final.values())
    if not solve:
        notes.append('no triz_solve call found in the leading session')
    if loose:
        notes.append('%d answers the server may not have recorded are in unconfirmed/ and in no count' % len(loose))
    run = {
        'question': question, 'condition': condition, 'repeat': repeat, 'attempt': attempt, 'run_id': run_id,
        'depth_profile': sin.get('profile') or 'server default',
        'question_text': clean.text(str(sin.get('question') or '')),
        'constraints_text': clean.text(str(sin.get('constraints') or '')),
        'started_at': solve['time'] if solve else min(times, default=None), 'ended_at': max(times, default=None),
        'completion': completion, 'looks_complete': completion['complete'],
        'models': {'expected': EXPECTED_MODEL, 'all_messages_by_model': dict(all_models),
                   'only_expected_model': set(all_models) - {NOT_A_MODEL} == {EXPECTED_MODEL}, 'rule_by_role': roles['verdict']},
        'lead': {'messages_by_model': dict(main['models']), 'output_tokens': main['output_tokens'], 'tools': dict(main['tools']),
                 'memory_index_chars': max(main['memory_index_chars'], default=0)},
        'helper_count': len(helpers), 'spawn_rounds': rounds, 'helpers': per_helper,
        'memory_index': {'helpers_with': sum(bool(x) for x in mem), 'helpers_without': sum(not x for x in mem),
                         'chars_min': min((x for x in mem if x), default=0), 'chars_max': max(mem, default=0)},
        'tools_total': dict(all_tools),
        'output_tokens_total': main['output_tokens'] + sum(h['output_tokens'] for h in helpers),
        'orders': {'issued': len(orders), 'answered_at_least_once': sum(bool(attempts.get(o[0])) for o in orders),
                   'accepted': final_n['accepted'], 'returned_at_least_once': sum(o[6] > 0 for o in orders),
                   'failed': final_n['failed'], 'open': len(still_open)},
        'submissions': {'submit_calls': len(subs), 'answers': len(history), 'by_outcome': dict(hist_n),
                        'confirmed_by': dict(collections.Counter(r[8] for r in history if r[8])),
                        'by_parse': {k: parse_n[k] for k in ('strict', 'raw_decode', 'repaired', 'failed')}},
        'other_runs': other_runs,
        'anomalies': {
            'answers_not_cleanly_parsed': bad_parse,
            'accepted_answers_without_usable_text': sorted(o for o, a in answers.items() if isinstance(a, dict) and '_unparsed_text' in a),
            'accepted_answers_with_two_possible_texts': sorted(uncertain),
            'unconfirmed_answers': sorted(loose),
            'submissions_with_count_mismatch': mismatched,
            'orders_returned_twice_or_more': {o[0]: o[6] for o in orders if o[6] >= 2},
            'orders_failed': [o for o, v in final.items() if v == 'failed'],
            'orders_without_stage_name': sorted(o for o in final if not stages.get(o)),
            'finished_helpers_with_zero_accepted_answers': [h['name'] for h in per_helper if h['finished'] and not h['answers_accepted']],
            'unreadable_transcript_lines': main['bad_lines'] + sum(h['bad_lines'] for h in helpers)},
        'notes': notes}

    if nest:  # one folder per question, condition, repeat, attempt and run id
        out = os.path.join(out, '%s_%s_r%d_a%d_%s' % (question, condition, repeat, attempt, run_id or 'no-run-id'))
    run['folder'] = os.path.basename(out.rstrip('/\\'))
    # -- write beside the target, then swap, so that nothing of an earlier collection stays
    old = os.path.join(out, 'run.json')
    if os.path.isdir(out) and os.listdir(out):
        if not os.path.exists(old):
            raise SystemExit('output folder is not empty and holds no collected run: %s' % os.path.basename(out))
        with open(old, encoding='utf-8') as f:
            had = json.load(f).get('run_id')
        if had != run_id:
            raise SystemExit('output folder %s holds run %s, not %s' % (os.path.basename(out), had, run_id))
    tmp = out.rstrip('/\\') + '.new'
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    for sub, group in (('answers', answers), ('unconfirmed', {o: clean.value(v) for o, v in loose.items()})):
        if sub == 'answers' or group:
            os.makedirs(os.path.join(tmp, sub))
        for oid, a in group.items():
            write_json(os.path.join(tmp, sub, re.sub(r'[^A-Za-z0-9_~\-]', '_', oid) + '.json'), a)
    write_csv(os.path.join(tmp, 'orders.csv'),
              ['order_id', 'stage', 'helper', 'submitted_at', 'outcome', 'answer_chars', 'times_returned', 'issued_at', 'confirmed_by'], orders)
    write_csv(os.path.join(tmp, 'answers_history.csv'), HISTORY_COLUMNS, history)
    for r, hh in other_history.items():
        write_csv(os.path.join(tmp, 'other_run_%s_history.csv' % re.sub(r'\W+', '-', r)), HISTORY_COLUMNS, safe(hh, {x[0] for x in hh if x[1]}))
    for path, name in ((status_file, 'status.txt'), (report_file, 'report.md')):
        if path:
            with open(path, encoding='utf-8-sig') as f:
                text = clean.text(f.read())
            with open(os.path.join(tmp, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
    run['redactions'] = dict(clean.hits)
    write_json(os.path.join(tmp, 'run.json'), run)
    write_json(os.path.join(tmp, 'summary.json'), summary)
    write_json(os.path.join(tmp, 'compliance.json'), compliance)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.replace(tmp, out)
    return run, summary, compliance


def one_line(run, s, c):
    return ('{q}_{c}{r} a{at} {id} {state} orders {a}/{i} accepted, {ret} returned, {f} failed, {op} open | helpers {h} in {n} rounds | '
            'res d0/1/2 {d0}/{d1}/{d2}, scopes {sc}, local {lb}+{la}, raw ideas {raw} (server {sraw}), unique {u} / {cl} / {of} | out tokens {tok} | '
            'depth-2: {v1}; local: {v2}; tools: {v3}; input: {v4}; settings: {v6}; models: {v7}{v5} | memory index {mm}-{mx}').format(
        q=run['question'], c=run['condition'], r='_r%d' % run['repeat'] if run['repeat'] > 1 else '', at=run['attempt'], id=run['run_id'],
        state='complete' if run['looks_complete'] else 'partial', a=run['orders']['accepted'], i=run['orders']['issued'],
        ret=run['submissions']['by_outcome'].get('returned', 0), f=run['orders']['failed'], op=run['orders']['open'], h=run['helper_count'],
        n=len(run['spawn_rounds']), d0=s['resources']['depth_0'], d1=s['resources']['depth_1'], d2=s['resources']['depth_2'],
        sc=s['scopes']['total'], lb=s['expansion']['local_problems_base'], la=s['expansion']['local_problems_added'],
        raw=s['raw_ideas']['total'], sraw=s['raw_ideas']['closing_line'], u=s['merging']['families_final_level'],
        cl=s['merging']['closing_line_unique_solutions'], of=s['merging']['ids_offered_for_selection'], tok=run['output_tokens_total'],
        v1=c['depth_2_off']['verdict'], v2=c['one_local_problem_per_scope']['verdict'], v3=c['helper_tools']['verdict'], v4=c['input']['verdict'],
        v6=c['settings']['verdict'], v7=c['models']['verdict'],
        v5='; replay: %d/%d identical, %s' % (c['replay']['identical'], c['replay']['compared'], c['replay']['verdict']) if 'replay' in c else '',
        mm=run['memory_index']['chars_min'], mx=run['memory_index']['chars_max'])


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Collect one evaluation run from local transcripts.')
    ap.add_argument('session')
    ap.add_argument('output')
    ap.add_argument('--question', required=True)
    ap.add_argument('--condition', required=True, choices=list('ABCD'))
    ap.add_argument('--repeat', type=int, default=1)
    ap.add_argument('--attempt', type=int, default=1)
    ap.add_argument('--status-file')
    ap.add_argument('--report-file')
    ap.add_argument('--input-file', help='evaluation input (question, fixed)')
    ap.add_argument('--replay-file', help='answers the run was meant to replay')
    ap.add_argument('--replay-agent', help='registered agent type of the replay worker')
    ap.add_argument('--by-run', action='store_true', help='output is a root; write <question>_<condition>_r<n>_a<n>_<run id>/ in it')
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(a.session, 'main.jsonl')):
        sys.exit('no session record: %s' % os.path.basename(a.session.rstrip('/\\')))
    for p in (a.input_file, a.replay_file):
        if p and not os.path.isfile(p):
            sys.exit('file not found: %s' % os.path.basename(p))
    print(one_line(*collect(a.session, a.output, a.question, a.condition, a.repeat, a.status_file, a.report_file,
                            a.input_file, a.replay_file, a.attempt, a.replay_agent, a.by_run)))


if __name__ == '__main__':
    main()
