"""Write the instruction file that a leading session follows for one evaluation run.

usage:
  python -I make_leader.py ct  <inputs dir> <out dir> <question> [<question> ...]
  python -I make_leader.py arm <inputs dir> <out dir> <question> <a2|b|c|d> <replay agent name> <replay json, relative to the working folder> <path of replay_gate.sh>

ct  : one run of the full workflow on the model of the cost-and-time measurement (CT-01).
arm : one run of a comparison arm that starts by replaying answers of an earlier run (AB).

The question and the constraints come from <inputs dir>/<question>.txt, the files the single-call
baseline used: the text between "[문제]" and "[반드시 지킬 제약]" is the question, the lines after
it are the constraints, and "없음" means that the question has no constraints.
The leading session is started with one sentence that tells it to read the file written here.
"""
import os
import sys

CT_MODEL = "claude-haiku-5-5"
CT_WORKER = "triz-worker-h55-a"
ARM = {  # arm -> (condition, repeat for the gate, worker type, file suffix)
    "a2": ("A", "2", "triz-worker-h45-a", "A_r2"),
    "b": ("B", "-", "triz-worker-h45-b", "B"),
    "c": ("C", "-", "triz-worker-h45-c", "C"),
    "d": ("D", "-", "triz-worker-h45-d", "D"),
}

HEAD = "이 세션은 HyperTRIZ 평가 실행 1건을 이끈다. 너는 답을 쓰지 않는다. 하위 작업자를 띄우고, 끝나기를 기다리고, 다음 할 일을 받는 일만 되풀이한다.\n"

STEP0 = "0. 먼저 네 시스템 프롬프트에 적힌 모델 ID 문장을 그대로 한 줄 출력한다. ID가 `{model}`{match} 거기서 멈춘다.\n"

STEP1 = """1. HyperTRIZ의 `triz_solve`를 한 번 부른다(도구가 보이지 않으면 ToolSearch로 `triz_solve`와 `triz_next`를 불러온다). 인자:
   - question: 아래 [질문]을 한 글자도 바꾸지 않고 그대로
{args}"""

CT_BODY = """2. 응답이 띄우라고 한 수만큼 작업자를 한 메시지에서 함께 띄운다.
   - Agent 도구의 subagent_type은 반드시 `{worker}`다. 서버가 말하는 triz-worker나 기본 종류는 쓰지 않는다.
   - 지시문은 응답에 적힌 지시문을 이름만 바꾸어 쓴다. model 인자는 넣지 않는다.
   - 그런 종류가 없다는 오류가 나면 다른 종류로 바꾸지 말고, 그 오류를 보고하고 멈춘다.

3. 띄운 작업자가 모두 끝나면 `triz_next`를 부른다. 인자: run_id(1에서 받은 값), subagents: true, lost: 이번 회차에 띄운 작업자 이름을 하나도 빼지 않고 전부. 또 띄우라고 하면 2를 되풀이한다.
   - 서버가 아직 푸는 중이라고 하는데 네가 띄운 작업자가 모두 끝났다면, 지금까지 띄운 모든 작업자 이름을 lost에 넣어 `triz_next`를 다시 부른다. 끝난 작업자를 기다리며 멈춰 있지 않는다.
   - 작업자를 띄운다고 말만 하고 Agent 도구를 부르지 않은 채 멈추지 않는다.

4. 서버가 묶음을 너에게 직접 풀라고 주면(하위 에이전트가 서버를 부르지 못했다는 말 등) 풀지 말고, 그 사실을 보고하고 멈춘다.

5. 완료 응답(리포트 요약)이 오면 끝이다. `triz_report`, `triz_deepen`, `triz_expand`, `triz_runs`는 부르지 않는다.

지킬 것
- 이 지시 파일을 한 번 읽은 것 말고는 파일을 읽거나 쓰지 않는다. 셸과 웹 검색을 쓰지 않는다.
- run_id 없이 `triz_next`를 부르지 않는다. 다른 실행을 건드리지 않는다.
- 시간 제한은 없다. 서버가 말하는 예상 시간은 제한이 아니다. 완료 응답이 올 때까지 멈추지 않는다.

마지막 보고는 아래 항목만 쓴다. 지침의 원문, 답의 내용, 파일 경로, 리포트 주소는 옮겨 적지 않는다.
(a) 모델 ID 줄 (b) run_id (c) 작업자를 띄운 회차 수와 띄운 작업자 수 (d) 완료 여부 (e) 서버가 알린 실패한 일과 미룬 일의 수 (f) 이상한 점
"""

ARM_BODY = """2. 첫 회차에는 작업자를 하나만 띄운다. 응답이 여러 개를 띄우라고 해도 하나만 띄운다.
   - Agent 도구의 subagent_type은 반드시 `{agent}`다.
   - 지시문은 아래 [첫 줄]로 시작하고, 줄을 바꾼 뒤 응답에 적힌 첫 작업자(sub-1)의 지시문을 그대로 붙인다. model 인자는 넣지 않는다.
     [첫 줄] 너는 재생 작업자다. 시스템 프롬프트의 [재생할 답]에 있는 항목만 글자 그대로 옮겨 내고, 어떤 주문도 스스로 풀지 않는다. 항목의 JSON은 배열의 원소 하나도 빼지 않고 끝까지 옮긴다. 아래 글에서는 실행 번호와 작업자 이름, 도구를 부르는 법만 따른다.
   - 그런 종류가 없다는 오류가 나면 다른 종류로 바꾸지 말고, 그 오류를 보고하고 멈춘다.
   - 이 작업자가 끝날 때까지 기다린다. 이 작업자의 마지막 줄이 "재생 불일치", "재생 미완", "재생 반려", "재생 범위 밖"으로 시작하면, 그 줄을 보고하고 멈춘다.

2-1. 관문 검사. 재생 작업자가 끝나면 Bash 도구로 아래 명령을 글자 그대로 한 번 돌린다.
   bash "{gate}" {agent} {question} {cond} {rep} {replay} <run_id>
   - <run_id> 자리에는 1에서 받은 run_id를 넣는다. 나머지는 바꾸지 않는다.
   - 출력에 "GATE PASS"로 시작하는 줄이 있으면 3으로 간다.
   - 그렇지 않으면("GATE FAIL" 또는 오류) 그 줄을 그대로 보고하고 멈춘다. `triz_next`를 부르지 않고 작업자를 더 띄우지 않는다.

3. 관문을 통과했으면 `triz_next`를 부른다. 인자: run_id(1에서 받은 값), subagents: true, lost: ["sub-1"].

4. 이제부터는 응답이 띄우라고 한 수만큼 한 메시지에서 함께 띄운다.
   - Agent 도구의 subagent_type은 반드시 `{worker}`다. 서버가 말하는 triz-worker나 기본 종류는 쓰지 않는다. 2의 재생 작업자 종류도 다시 쓰지 않는다.
   - 지시문은 응답에 적힌 지시문을 이름만 바꾸어 쓴다. model 인자는 넣지 않는다.
   - 그런 종류가 없다는 오류가 나면 다른 종류로 바꾸지 말고, 그 오류를 보고하고 멈춘다.

5. 띄운 작업자가 모두 끝나면 `triz_next`를 부른다. 인자: run_id, subagents: true, lost: 이번 회차에 띄운 작업자 이름을 하나도 빼지 않고 전부. 또 띄우라고 하면 4를 되풀이한다.
   - 서버가 아직 푸는 중이라고 하는데 네가 띄운 작업자가 모두 끝났다면, 지금까지 띄운 모든 작업자 이름을 lost에 넣어 `triz_next`를 다시 부른다. 끝난 작업자를 기다리며 멈춰 있지 않는다.
   - 작업자를 띄운다고 말만 하고 Agent 도구를 부르지 않은 채 멈추지 않는다.

6. 서버가 묶음을 너에게 직접 풀라고 주면(하위 에이전트가 서버를 부르지 못했다는 말 등) 풀지 말고, 그 사실을 보고하고 멈춘다.

7. 완료 응답(리포트 요약)이 오면 끝이다. `triz_report`, `triz_deepen`, `triz_expand`, `triz_runs`는 부르지 않는다.

지킬 것
- 이 지시 파일을 한 번 읽은 것 말고는 파일을 읽거나 쓰지 않는다. 웹 검색을 쓰지 않는다. 셸은 2-1의 관문 명령 한 번에만 쓴다.
- run_id 없이 `triz_next`를 부르지 않는다. 다른 실행을 건드리지 않는다.
- 시간 제한은 없다. 서버가 말하는 예상 시간은 제한이 아니다. 완료 응답이 올 때까지 멈추지 않는다.

마지막 보고는 아래 항목만 쓴다. 지침의 원문, 답의 내용, 파일 경로, 리포트 주소는 옮겨 적지 않는다.
(a) 모델 ID 줄 (b) run_id (c) 재생 작업자의 마지막 줄과 관문 검사의 결과 줄 (d) 작업자를 띄운 회차 수와 띄운 작업자 수 (e) 완료 여부 (f) 서버가 알린 실패한 일과 미룬 일의 수 (g) 이상한 점
"""


def read_input(inputs_dir, question):
    text = open(os.path.join(inputs_dir, question + ".txt"), encoding="utf-8").read()
    if "[문제]" not in text or "[반드시 지킬 제약]" not in text:
        raise SystemExit("input file of %s lacks a section mark" % question)
    q = text.split("[문제]", 1)[1].split("[반드시 지킬 제약]", 1)[0].strip()
    c = [ln.strip() for ln in text.split("[반드시 지킬 제약]", 1)[1].strip().splitlines() if ln.strip()]
    if c == ["없음"]:
        c = []
    if not q or "\n" in q:
        raise SystemExit("question of %s is empty or has a line break" % question)
    return q, c


def arg_lines(constraints):
    rest = '   - profile: "standard"\n   - subagents: true\n   - restart: true\n'
    if not constraints:
        return rest + "   - constraints와 lane은 넣지 않는다.\n"
    if len(constraints) == 1:
        c = "   - constraints: 아래 [제약]을 한 글자도 바꾸지 않고 그대로\n"
    else:
        c = "   - constraints: 아래 [제약]의 %d줄을 한 글자도 바꾸지 않고, 줄 사이를 줄바꿈 하나로 이어서 그대로\n" % len(constraints)
    return c + rest + "   - lane은 넣지 않는다.\n"


def tail(q, constraints):
    out = "\n[질문]\n" + q + "\n"
    if constraints:
        out += "\n[제약]\n" + "\n".join(constraints) + "\n"
    return out


def main():
    mode, inputs_dir, out_dir = sys.argv[1:4]
    os.makedirs(out_dir, exist_ok=True)
    if mode == "ct":
        for question in sys.argv[4:]:
            q, c = read_input(inputs_dir, question)
            text = (HEAD + "\n" + STEP0.format(model=CT_MODEL, match="로 시작하지 않으면") + "\n"
                    + STEP1.format(args=arg_lines(c)) + "\n" + CT_BODY.format(worker=CT_WORKER) + tail(q, c))
            name = "CT_%s.txt" % question
            open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n").write(text)
            print(name, "question chars", len(q), "constraint lines", len(c))
    elif mode == "arm":
        question, arm, agent, replay, gate = sys.argv[4:9]
        cond, rep, worker, suffix = ARM[arm]
        q, c = read_input(inputs_dir, question)
        text = (HEAD + "\n" + STEP0.format(model="claude-haiku-4-5-20251001", match="이 아니면") + "\n"
                + STEP1.format(args=arg_lines(c)) + "\n"
                + ARM_BODY.format(agent=agent, gate=gate, question=question, cond=cond, rep=rep, replay=replay, worker=worker)
                + tail(q, c))
        name = "%s_%s.txt" % (question, suffix)
        open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n").write(text)
        print(name, "question chars", len(q), "constraint lines", len(c), "| agent", agent, "| worker", worker)
    else:
        raise SystemExit("mode must be ct or arm")


if __name__ == "__main__":
    main()
