#!/usr/bin/env python3
"""Turn the local transcripts of one evaluation run into publishable records.

usage: python -I eval_collect.py <session folder> <output run folder>
         --question Q-004 --condition A [--repeat 2] [--status-file f] [--report-file f]
         [--input-file Q004_input.json] [--replay-file replay.json]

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


def parse_answers(raw):
    """-> list of (key, answer or None, size in characters, how, repair).

    how: 'strict'      the string is valid JSON (or arrived as an object)
         'raw_decode'  valid JSON followed by extra characters
         'repaired'    brackets were missing or spurious
         'failed'      not readable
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
    bad = 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except ValueError:
                bad += 1  # a snapshot may cut the last line
                continue
            if r.get('type') not in ('assistant', 'user'):
                continue
            ts, m = r.get('timestamp') or '', r.get('message') or {}
            if ts:
                times.append(ts)
            content = m.get('content')
            if r['type'] == 'assistant':
                mid = m.get('id') or 'row%d' % n
                out = (m.get('usage') or {}).get('output_tokens') or 0
                old = msgs.get(mid, (None, 0))
                msgs[mid] = (m.get('model') or 'unknown', max(out, old[1]))
            for b in content if isinstance(content, list) else []:
                if b.get('type') == 'tool_use' and b.get('id') not in calls:
                    calls[b['id']] = {'id': b['id'], 'name': tool_name(b.get('name') or ''),
                                      'input': b.get('input') or {}, 'time': ts,
                                      'result': None, 'result_time': '', 'error': False}
                elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls and b['tool_use_id'] not in seen:
                    seen.add(b['tool_use_id'])
                    calls[b['tool_use_id']].update(result=result_text(b), result_time=ts, error=bool(b.get('is_error')))
    return {'models': collections.Counter(v[0] for v in msgs.values()),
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
            'not_used': set(re.findall(r'^- (' + OID + r'):', section(text, '쓰지 않은 답'), re.M))}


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
    try:
        return int(res.get('depth'))
    except (TypeError, ValueError):
        return None


def rkey(rid):
    """'R12' and 'ENV-S1-R12' -> 'R12'"""
    m = re.search(r'R\d+$', str(rid))
    return m.group(0) if m else str(rid)


def build_summary(answers, stages):
    """Counts from accepted answers only. answers: order id -> object."""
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
    raw = {st: sum(len(dicts(a, f)) for _, a in by[st]) for st, f in IDEATION.items()}
    s['raw_ideas'] = {'by_stage': raw, 'total': sum(raw.values())}

    # merging happens in steps that share one stage name; the order id tells them apart:
    #  group-*  raw idea refs (U..) -> groups[] with variants[]; each variant is one entry (E..)
    #  review-* entries -> families[]: 'lead' + 'same' (duplicates) + 'options' (versions)
    grp = [(o, a) for o, a in by[ST_MERGE] if 'groups' in a]
    rev = [(o, a) for o, a in by[ST_MERGE] if 'families' in a]
    refs = [str(r) for _, a in grp for g in dicts(a, 'groups') for v in dicts(g, 'variants') for r in lst(v, 'refs')]
    fams = [f for _, a in rev for f in dicts(a, 'families')]
    entries = sum(len(lst(g, 'variants')) for _, a in grp for g in dicts(a, 'groups'))
    opts = sum(len(lst(f, 'options')) for f in fams)
    s['merging'] = {
        'grouping_orders': len(grp), 'groups': sum(len(lst(a, 'groups')) for _, a in grp),
        'group_variants_entries': entries,
        'raw_ideas_referenced': len(set(refs)), 'raw_ideas_referenced_twice_or_more':
            sum(n > 1 for n in collections.Counter(refs).values()),
        'excluded': sum(len(lst(a, 'excluded')) for _, a in grp),
        'unassigned': sum(len(lst(a, 'unassigned')) for _, a in grp),
        'review_orders': len(rev),
        # None until a review answer exists; a family = one unique solution,
        # its versions = the lead plus 'options'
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


def build_compliance(cond, summary, answers, stages, helpers):
    multi = {k: n for k, n in summary['expansion']['local_problems_per_scope'].items() if n > 1}
    d2, deeper = summary['resources']['depth_2'], summary['resources']['deeper_or_missing_depth']
    need_d2, need_ifr = cond in 'CD', cond in 'BD'
    alt_ids = sorted(o for o in stages if re.search(r'-IFR[1-9]\d*(?:[-~])', o))  # work on added pairs
    have_res = any(stages.get(o) == ST_RESOURCE for o in answers)
    have_exp = any(stages.get(o) == ST_EXPAND for o in answers)

    def verdict(applies, seen, ok):
        return 'not applicable' if not applies else ('no data yet' if not seen else ('pass' if ok else 'violation'))
    outside = collections.defaultdict(dict)
    for h in helpers:
        for t, n in h['tools'].items():
            if t not in ALLOWED_HELPER_TOOLS:
                outside[t][h['name']] = n
    return {
        'condition': cond,
        'depth_2_off': {'required': need_d2, 'depth_2_resources': d2, 'deeper_or_missing_depth': deeper,
                        'scopes_citing_depth_2_resource': summary['scopes']['citing_depth_2_resource'],
                        'verdict': verdict(need_d2, have_res, d2 == 0 and deeper == 0 and summary['scopes']['citing_depth_2_resource'] == 0)},
        'one_local_problem_per_scope': {'required': need_ifr, 'scopes_analysed': summary['expansion']['scopes_analysed'],
                                        'scopes_with_more_than_one': len(multi), 'which': multi,
                                        'orders_spent_on_added_pairs': len(alt_ids),
                                        'verdict': verdict(need_ifr, have_exp, not multi)},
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


def as_object(v):
    if isinstance(v, str):
        try:
            return DEC.raw_decode(v.strip())[0]
        except ValueError:
            pass
    return v


def check_replay(path, answers, stages, parse_of):
    """Compare raw accepted answers with the replay entries of the same stage and label."""
    with open(path, encoding='utf-8-sig') as f:
        ref = json.load(f)
    rows = []
    for e in ref.get('entries') or []:
        ids = sorted(o for o in answers if stages.get(o) == e.get('stage') and o.split('~')[0] == e.get('label'))
        want = as_object(e.get('answer'))
        # == would treat 1, 1.0 and true alike; compare the canonical text instead
        canon = json.dumps(want, ensure_ascii=False, sort_keys=True)
        same = [o for o in ids if json.dumps(as_object(answers[o]), ensure_ascii=False, sort_keys=True) == canon]
        row = {'stage': e.get('stage'), 'label': e.get('label'), 'order_ids': ids, 'identical': bool(ids) and len(same) == len(ids)}
        if ids:
            row['parse'] = [parse_of.get(o, '') for o in ids]
        else:
            row['reason'] = 'no accepted answer for this stage and label'
        rows.append(row)
    return {'source_run': ref.get('source_run'), 'source_condition': ref.get('source_condition'),
            'entries': rows, 'identical': sum(r['identical'] for r in rows), 'compared': len(rows),
            'verdict': 'pass' if rows and all(r['identical'] for r in rows) else 'violation'}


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


def collect(src, out, question, condition, repeat=1, status_file=None, report_file=None,
            input_file=None, replay_file=None):
    clean = Cleaner()
    main = read_session(os.path.join(src, 'main.jsonl'))
    notes = []

    # -- leading session: solve input, spawn rounds
    solve = next((c for c in main['calls'] if c['name'].endswith('triz_solve')), None)
    sin = solve['input'] if solve else {}
    run_id = None
    for c in main['calls']:  # first run id the server gave back, else the one asked for
        if 'triz_' in c['name']:
            m = RUN_ID.search(c['result'] or '') or RUN_ID.search(json.dumps(c['input']))
            if m:
                run_id = m.group(0)
                break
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

    # -- bundles: order id -> stage, first issue time, who holds it
    stages, issued, holders = {}, {}, collections.defaultdict(set)
    everyone = [dict(main, name='lead')] + helpers
    for h in everyone:
        for c in h['calls']:
            if 'triz_' not in c['name'] or not c['result']:
                continue
            for oid, st in bundle_orders(c['result']).items():
                stages[oid] = stages.get(oid) or st
                issued[oid] = min(issued.get(oid, c['result_time']), c['result_time'])
                holders[h['name']].add(oid)

    # -- submissions, in time order
    subs = sorted(((c['time'], h['name'], c) for h in everyone for c in h['calls']
                   if c['name'].endswith('triz_submit')), key=lambda x: x[:2])
    history, answers = [], {}
    bad_parse, mismatched = [], []
    for ts, who, c in subs:
        parsed = parse_answers(c['input'].get('answers'))
        res = read_outcome(c['result'] or '')
        for group in ('returned', 'failed'):
            for oid, st in res[group].items():
                stages[oid] = stages.get(oid) or st
        rows, accepted = [], 0
        for key, val, size, how, repair in parsed:
            oid = key
            if key not in stages:  # the server also accepts an id without its suffix
                near = [o for o in holders[who] if o.split('~')[0] == key and o not in answers]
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
                accepted += 1
            rows.append([oid, val, size, how, outcome, repair])
        found = {r[0] for r in rows}
        for group, label in ((res['returned'], 'returned'), (res['failed'], 'failed'), (res['not_used'], 'not_used')):
            rows += [[oid, None, 0, 'failed', label, 'order not found in the text'] for oid in group if oid not in found]
        if not rows:  # nothing readable and no order named by the server
            rows = [['unknown', None, 0, 'failed', 'error' if c['error'] else 'unknown_order', 'no order found in the text']]
        if c['result'] is not None and not c['error'] and accepted != res['n_accepted']:
            # The server read fewer answers than this script (an order swallowed by a
            # neighbour's unclosed bracket). With no answer recorded none was accepted;
            # otherwise it cannot be told which, so they are kept but marked.
            for r in rows:
                if r[4] == 'accepted' and res['n_accepted'] < accepted:
                    r[4] = 'not_recognised' if res['n_accepted'] == 0 else 'accepted_unconfirmed'
            mismatched.append({'time': ts, 'helper': who, 'accepted_by_server': res['n_accepted'], 'accepted_here': accepted})
        for oid, val, size, how, outcome, repair in rows:
            safe = clean.text(oid) if oid in stages else 'unknown'
            history.append([safe, stages.get(oid, ''), who, ts, outcome, size, how, repair])
            if how == 'failed' or repair == 'inside':
                bad_parse.append({'order_id': safe, 'helper': who, 'time': ts, 'outcome': outcome, 'parse': how, 'repair': repair})
            if outcome == 'accepted' or (outcome == 'accepted_unconfirmed' and oid not in answers):
                answers[oid] = val if how != 'failed' else {'_unparsed_text': val}

    # -- one row per order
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
                       sum(r[4] == 'returned' for r in tries), issued.get(oid, '')])

    final = {o[0]: o[4] for o in orders}
    replay = None
    if replay_file:
        how_of = {r[0]: r[6] for r in history if r[4] in ('accepted', 'accepted_unconfirmed')}
        replay = check_replay(replay_file, answers, stages, how_of)  # before anything is cleaned
    answers = {o: clean.value(a) for o, a in answers.items()}
    summary = build_summary(answers, stages)
    compliance = build_compliance(condition, summary, answers, stages, helpers)
    if not input_file:  # default: <code>_input.json beside the sessions folder
        guess = os.path.join(src, '..', '..', question.replace('-', '') + '_input.json')
        input_file = guess if os.path.isfile(guess) else None
    compliance['input'] = check_input(sin, input_file, question)
    if replay:
        compliance['replay'] = clean.value(replay)

    # -- run.json
    per_helper = []
    for h in helpers:
        mine = [r for r in history if r[2] == h['name']]
        per_helper.append({
            'name': h['name'], 'agent_type': h['agent_type'], 'round': h['round'], 'finished': h['finished'],
            'started_at': min(h['times'], default=None), 'ended_at': max(h['times'], default=None),
            'messages_by_model': dict(h['models']), 'output_tokens': h['output_tokens'], 'tools': dict(h['tools']),
            'answers_accepted': sum(r[4] == 'accepted' for r in mine), 'answers_returned': sum(r[4] == 'returned' for r in mine)})
    all_models = collections.Counter(main['models'])
    all_tools = collections.Counter(main['tools'])
    for h in helpers:
        all_models.update(h['models'])
        all_tools.update(h['tools'])
    times = main['times'] + [t for h in helpers for t in h['times']]
    hist_n = collections.Counter(r[4] for r in history)
    parse_n = collections.Counter(r[6] for r in history)
    final_n = collections.Counter(final.values())
    done_stages = {stages.get(o) for o, v in final.items() if v == 'accepted'}
    if not solve:
        notes.append('no triz_solve call found in the leading session')
    run = {
        'question': question, 'condition': condition, 'repeat': repeat, 'run_id': run_id,
        'depth_profile': sin.get('profile') or 'server default',
        'question_text': clean.text(str(sin.get('question') or '')),
        'constraints_text': clean.text(str(sin.get('constraints') or '')),
        'started_at': solve['time'] if solve else min(times, default=None), 'ended_at': max(times, default=None),
        # inferred: the closing stages are answered and no issued order is open
        'looks_complete': {ST_SUMMARY, ST_PATENT, ST_QA} <= done_stages and not final_n['not_answered'] and not final_n['returned'],
        'models': {'expected': EXPECTED_MODEL, 'all_messages_by_model': dict(all_models),
                   'only_expected_model': set(all_models) == {EXPECTED_MODEL}},
        'lead': {'messages_by_model': dict(main['models']), 'output_tokens': main['output_tokens'], 'tools': dict(main['tools'])},
        'helper_count': len(helpers), 'spawn_rounds': rounds, 'helpers': per_helper,
        'tools_total': dict(all_tools),
        'output_tokens_total': main['output_tokens'] + sum(h['output_tokens'] for h in helpers),
        'orders': {'issued': len(orders), 'answered_at_least_once': sum(bool(attempts.get(o[0])) for o in orders),
                   'accepted': final_n['accepted'], 'returned_at_least_once': sum(o[6] > 0 for o in orders),
                   'failed': final_n['failed'], 'open': final_n['not_answered'] + final_n['returned'] + final_n['not_recognised'] + final_n['no_result'] + final_n['error']},
        'submissions': {'submit_calls': len(subs), 'answers': len(history), 'by_outcome': dict(hist_n),
                        'by_parse': {k: parse_n[k] for k in ('strict', 'raw_decode', 'repaired', 'failed')}},
        'anomalies': {
            'answers_not_cleanly_parsed': bad_parse,
            'accepted_answers_without_usable_text': sorted(o for o, a in answers.items() if isinstance(a, dict) and '_unparsed_text' in a),
            'submissions_with_count_mismatch': mismatched,
            'orders_returned_twice_or_more': {o[0]: o[6] for o in orders if o[6] >= 2},
            'orders_failed': [o for o, v in final.items() if v == 'failed'],
            'orders_without_stage_name': sorted(o for o in final if not stages.get(o)),
            'finished_helpers_with_zero_accepted_answers': [h['name'] for h in per_helper if h['finished'] and not h['answers_accepted']],
            'unreadable_transcript_lines': main['bad_lines'] + sum(h['bad_lines'] for h in helpers)},
        'notes': notes}

    # -- write (answers/ is rebuilt so that a re-run leaves nothing stale)
    os.makedirs(out, exist_ok=True)
    adir = os.path.join(out, 'answers')
    if os.path.isdir(adir):
        shutil.rmtree(adir)
    os.makedirs(adir)
    for oid, a in answers.items():
        write_json(os.path.join(adir, re.sub(r'[^A-Za-z0-9_~\-]', '_', oid) + '.json'), a)
    write_csv(os.path.join(out, 'orders.csv'),
              ['order_id', 'stage', 'helper', 'submitted_at', 'outcome', 'answer_chars', 'times_returned', 'issued_at'], orders)
    write_csv(os.path.join(out, 'answers_history.csv'),
              ['order_id', 'stage', 'helper', 'submitted_at', 'outcome', 'answer_chars', 'parse', 'repair'], history)
    for path, name in ((status_file, 'status.txt'), (report_file, 'report.md')):
        if path:
            with open(path, encoding='utf-8-sig') as f:
                text = clean.text(f.read())
            with open(os.path.join(out, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
    run['redactions'] = dict(clean.hits)
    write_json(os.path.join(out, 'run.json'), run)
    write_json(os.path.join(out, 'summary.json'), summary)
    write_json(os.path.join(out, 'compliance.json'), compliance)
    return run, summary, compliance


def one_line(run, s, c):
    return ('{q}_{c}{r} {state} orders {a}/{i} accepted, {ret} returned, {f} failed | helpers {h} in {n} rounds | '
            'res d0/1/2 {d0}/{d1}/{d2}, scopes {sc}, local {lb}+{la}, raw ideas {raw}, unique {u} | out tokens {tok} | '
            'depth-2: {v1}; local: {v2}; tools: {v3}; input: {v4}{v5} | models {m}').format(
        q=run['question'], c=run['condition'], r='_r%d' % run['repeat'] if run['repeat'] > 1 else '',
        state='complete' if run['looks_complete'] else 'partial', a=run['orders']['accepted'], i=run['orders']['issued'],
        ret=run['submissions']['by_outcome'].get('returned', 0), f=run['orders']['failed'], h=run['helper_count'],
        n=len(run['spawn_rounds']), d0=s['resources']['depth_0'], d1=s['resources']['depth_1'], d2=s['resources']['depth_2'],
        sc=s['scopes']['total'], lb=s['expansion']['local_problems_base'], la=s['expansion']['local_problems_added'],
        raw=s['raw_ideas']['total'], u=s['merging']['unique_solutions'], tok=run['output_tokens_total'],
        v1=c['depth_2_off']['verdict'], v2=c['one_local_problem_per_scope']['verdict'], v3=c['helper_tools']['verdict'], v4=c['input']['verdict'],
        v5='; replay: %d/%d identical' % (c['replay']['identical'], c['replay']['compared']) if 'replay' in c else '',
        m=','.join(run['models']['all_messages_by_model']))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Collect one evaluation run from local transcripts.')
    ap.add_argument('session')
    ap.add_argument('output')
    ap.add_argument('--question', required=True)
    ap.add_argument('--condition', required=True, choices=list('ABCD'))
    ap.add_argument('--repeat', type=int, default=1)
    ap.add_argument('--status-file')
    ap.add_argument('--report-file')
    ap.add_argument('--input-file', help='evaluation input (question, fixed)')
    ap.add_argument('--replay-file', help='answers the run was meant to replay')
    a = ap.parse_args()
    print(one_line(*collect(a.session, a.output, a.question, a.condition, a.repeat, a.status_file, a.report_file,
                            a.input_file, a.replay_file)))


if __name__ == '__main__':
    main()
