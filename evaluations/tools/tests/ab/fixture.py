"""Small made-up session records in the shape the collector reads. No text of the product's server
is used: only the headings and markers the tools look for."""
import json
import os
import sys

HAIKU, SONNET = 'claude-haiku-4-5-20251001', 'claude-sonnet-5-6'
RUN, RUN2 = 'ht-20270101-000000-aaaaaa', 'ht-20270101-000001-bbbbbb'
T = 'mcp__x__'
RED, READ, RES, PICK, EXP = '문제 재정의', '읽는 사람이 찾을 것', '자원과 범위 분석', '분석할 범위 고르기', '문제 확장 분석'
IDEA, GROUP = '모순행렬 발상', '같은 해법 묶기'
LAST = ['핵심 요약', '특허 방향', '예상 질문과 답']


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def js(path, obj):
    put(path, json.dumps(obj, ensure_ascii=False, indent=1))


class Session:
    def __init__(self, folder, question='모의 질문', constraints='', run=RUN, **solve):
        self.dir, self.n, self.run, self.helpers = folder, 0, run, []
        given = {'question': question, 'profile': 'standard', 'subagents': True, 'restart': True, **solve}
        if constraints:
            given['constraints'] = constraints
        given = {k: v for k, v in given.items() if v is not None}
        self.lead = [self.user('시작')]
        self.call(self.lead, T + 'triz_solve', given, 'run_id: %s\n' % run)

    def stamp(self):
        self.n += 1
        return '2027-01-01T00:%02d:%02dZ' % divmod(self.n, 60)

    def user(self, text):
        return {'type': 'user', 'timestamp': self.stamp(), 'message': {'role': 'user', 'content': text}}

    def call(self, rows, name, given, result, model=HAIKU, kind='tool_use', error=False):
        i = 'c%d' % (self.n + 1)
        rows.append({'type': 'assistant', 'timestamp': self.stamp(), 'message': {
            'id': 'm' + i, 'model': model, 'usage': {'output_tokens': 10}, 'content': [{'type': kind, 'id': i, 'name': name, 'input': given}]}})
        if result is not None:
            rows.append({'type': 'user', 'timestamp': self.stamp(), 'message': {
                'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': i, 'content': result, **({'is_error': True} if error else {})}]}})
        return i

    def helper(self, orders, answers=None, model=HAIKU, agent='general-purpose', reply=None, run=None, extra=(), memory=None, returned=()):
        """orders: {order id: (stage, answer)}; answers: what is submitted, if not that."""
        run = run or self.run
        k = len(self.helpers) + 1
        rows = [self.user('sub-%d' % k)]
        if memory is not None:
            rows.append({'type': 'attachment', 'attachment': {'type': 'instructions', 'files': [{'path': 'm/MEMORY.md', 'content': 'x' * memory}]}})
        spawn = self.call(self.lead, 'Agent', {'description': 'sub-%d' % k, 'subagent_type': agent}, 'ok')
        bundle = 'run_id: %s\n# 작업 묶음: 모의, 묶음\n' % run + ''.join('## 주문 %s (%s)\n내용\n' % (o, s) for o, (s, _) in orders.items())
        self.call(rows, T + 'triz_next', {'run_id': run, 'worker': 'sub-%d' % k}, bundle, model)
        for name, kind in extra:
            self.call(rows, name, {}, 'x', model, kind)
        given = answers if answers is not None else {o: a for o, (_, a) in orders.items()}
        if given:
            if reply is None:
                back = ''.join('%s (%s)\n' % (o, orders[o][0]) for o in returned)
                reply = '답 %d개를 기록했습니다.\n' % (len(given) - len(returned)) + ('## 고칠 답\n' + back if back else '')
            self.call(rows, T + 'triz_submit', {'run_id': run, 'worker': 'sub-%d' % k, 'answers': json.dumps(given, ensure_ascii=False)}, reply or None, model)
        self.helpers.append((rows, {'description': 'sub-%d' % k, 'agentType': agent, 'toolUseId': spawn, 'finished': True}))

    def done(self, line='원 아이디어 1개 → 고유 해법 1개 → 심층 연구 1개'):
        self.call(self.lead, T + 'triz_next', {'run_id': self.run}, '# 완료: 리포트가 준비되었습니다\nrun_id: %s\n%s\n' % (self.run, line))

    def write(self):
        put(os.path.join(self.dir, 'main.jsonl'), ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in self.lead))
        for k, (rows, meta) in enumerate(self.helpers, 1):
            put(os.path.join(self.dir, 'subagents', 'agent-%d.jsonl' % k), ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
            js(os.path.join(self.dir, 'subagents', 'agent-%d.meta.json' % k), meta)
        return self.dir


def resource(depth=1, refs=('R1', 'R2'), catalog=None):
    cat = [{'resource_id': 'R1', 'name': 'a', 'depth': 0}, {'resource_id': 'R2', 'name': 'b', 'depth': depth, 'parent_id': 'R1'}]
    return {'resource_catalog': cat if catalog is None else catalog,
            'problem_sets': [{'set_id': 'P1', 'is_original': True, 'scopes': [{'scope_id': 'S1', 'scope_level': 'TARGET', 'resource_ids': list(refs)}]}]}


def pair(n=0, original=True, scope='S1'):
    return {'local_problem_id': '%s-IFR%d' % (scope, n), 'is_original_ifr': original, 'text': 'p%d' % n}


def expansion(pairs, scope='S1'):
    return {'scope_id': scope, 'local_problems': pairs}


def analysis(res=None, pairs=None):
    """The first five stages, as {order id: (stage, answer)}."""
    return {'Q1~a1': (RED, {'problems': [{'t': 'x'}]}), 'Q1~a2': (READ, {'needs': ['n']}), 'S-P1~a3': (RES, res or resource()),
            'scopes1~a4': (PICK, {'selected': ['S1']}), 'S1~a5': (EXP, expansion([pair()] if pairs is None else pairs))}


def tail():
    return {'%s~z%d' % (x, i): (s, {'v': i}) for i, (x, s) in enumerate(zip(('core', 'patent', 'qa'), LAST))}


def replay(orders, question='Q-904', source='A', run=RUN, kind='analysis', **more):
    return {'question': question, 'source_condition': source, 'source_run': run, 'kind': kind,
            'entries': [{'stage': s, 'label': o.split('~')[0], 'answer': a} for o, (s, a) in orders.items()], **more}


sys.dont_write_bytecode = True
