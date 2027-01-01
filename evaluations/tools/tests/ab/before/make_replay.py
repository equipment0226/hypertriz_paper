"""Build the replay list and the replay-worker definition for one evaluation run.

usage:
  python -I make_replay.py <kind> <collected source run dir> <agent name> <arm a|b|c|d> <agents dir> <replay json out> [<collected base run dir>]

The optional last argument is the collected folder of the question's base run (condition A). The answer
of the question-level stage "읽는 사람이 찾을 것" is taken from it, so that every run of a question
shares it. Without the argument it is taken from the source run.

kind = stage1    : replay the problem-redefinition answer of the source run.
kind = analysis  : replay problem redefinition, resource-and-scope analysis, choice of scopes and
                   problem-expansion analysis of the source run, after removing from each
                   problem-expansion answer every local problem that is not the original pair
                   (is_original_ifr != true). This applies the "no additional local problems"
                   condition by script instead of by instruction.

The source is a folder written by eval_collect.py (orders.csv + answers/). Only answers the
server accepted are used. Nothing but model-written answers of the source run is stored.
"""
import csv, json, os, sys, hashlib

READER = "읽는 사람이 찾을 것"
STAGES = {
    "stage1": ["문제 재정의", READER],
    "analysis": ["문제 재정의", READER, "자원과 범위 분석", "분석할 범위 고르기", "문제 확장 분석"],
}
ARM_RULES = {
    "a": ["없음. 모든 주문을 지침대로 푼다."],
    "b": ["'문제 확장 분석' 주문에서는 범위가 준 원래의 문제와 IFR의 쌍 하나만 국소 문제로 적는다. 새 국소 문제나 새 IFR을 하나도 더하지 않는다.",
          "다른 주문은 지침대로 푼다."],
    "c": ["'자원과 범위 분석' 주문에서는 자원을 깊이 0과 깊이 1까지만 적는다. 깊이 1 자원을 다시 나눈 깊이 2 자원은 하나도 적지 않는다. 범위가 인용하는 자원도 깊이 0과 1에서만 고른다.",
          "다른 주문은 지침대로 푼다."],
    "d": ["'자원과 범위 분석' 주문에서는 자원을 깊이 0과 깊이 1까지만 적는다. 깊이 1 자원을 다시 나눈 깊이 2 자원은 하나도 적지 않는다. 범위가 인용하는 자원도 깊이 0과 1에서만 고른다.",
          "'문제 확장 분석' 주문에서는 범위가 준 원래의 문제와 IFR의 쌍 하나만 국소 문제로 적는다. 새 국소 문제나 새 IFR을 하나도 더하지 않는다.",
          "다른 주문은 지침대로 푼다."],
}

def main():
    kind, src, agent, arm, agents_dir, out_json = sys.argv[1:7]
    base = sys.argv[7] if len(sys.argv) > 7 else src
    want = STAGES[kind]
    run = json.load(open(os.path.join(src, "run.json"), encoding="utf-8"))
    def load(d):
        rs = list(csv.DictReader(open(os.path.join(d, "orders.csv"), encoding="utf-8-sig")))
        for r in rs:
            r["_dir"] = d
        hh = {}
        hp = os.path.join(d, "answers_history.csv")
        if os.path.exists(hp):
            for h in csv.DictReader(open(hp, encoding="utf-8-sig")):
                hh.setdefault((d, h.get("order_id")), []).append(h)
        return rs, hh
    rows, hist = load(src)
    rows = [r for r in rows if r["stage"] != READER]
    brows, bhist = load(base)
    rows += [r for r in brows if r["stage"] == READER]
    hist.update(bhist)
    entries, notes, removed = [], [], 0
    for r in rows:
        if r["stage"] not in want:
            continue
        src_dir = r["_dir"]
        if r["outcome"] != "accepted":
            sys.exit("order %s of stage %s is not accepted (%s)" % (r["order_id"], r["stage"], r["outcome"]))
        ans = json.load(open(os.path.join(src_dir, "answers", r["order_id"] + ".json"), encoding="utf-8"))
        if "_unparsed_text" in ans:
            sys.exit("order %s has no readable answer" % r["order_id"])
        parses = [h.get("parse") for h in hist.get((src_dir, r["order_id"]), []) if h.get("outcome") == "accepted"]
        repairs = [h.get("repair") for h in hist.get((src_dir, r["order_id"]), []) if h.get("outcome") == "accepted"]
        if any(x == "inside" for x in repairs):
            # an answer whose JSON the collector had to repair inside a value: allowed only when the
            # order id is named in REPLAY_ALLOW_INSIDE after a look at the raw text
            if r["order_id"] not in os.environ.get("REPLAY_ALLOW_INSIDE", "").split(","):
                sys.exit("order %s was read with an inside repair; inspect by hand" % r["order_id"])
            notes.append("inside repair allowed for %s" % r["order_id"])
        if r["stage"] == "문제 확장 분석" and kind == "analysis":
            lps = ans.get("local_problems") or []
            keep = [lp for lp in lps if lp.get("is_original_ifr") is True]
            if not keep and len(lps) == 1 and r["order_id"] in os.environ.get("REPLAY_KEEP_SOLE", "").split(","):
                # the source answer holds one local problem and does not mark it as the original pair:
                # it stays as the scope's only local problem (the order id is named in REPLAY_KEEP_SOLE
                # after a look at the answer), so the scope has one local problem in both runs
                keep = lps
                notes.append("sole local problem kept for %s" % r["order_id"])
            if len(keep) != 1:
                sys.exit("order %s: %d original pairs among %d local problems" % (r["order_id"], len(keep), len(lps)))
            removed += len(lps) - len(keep)
            ans = dict(ans)
            ans["local_problems"] = keep
        entries.append({"stage": r["stage"], "label": r["order_id"].split("~")[0], "answer": ans,
                        "source_order": r["order_id"], "source_parse": (parses[-1] if parses else "")})
    for st in want:
        if not any(e["stage"] == st for e in entries):
            sys.exit("no accepted answer for stage %s" % st)
    entries.sort(key=lambda e: (want.index(e["stage"]), e["label"]))
    doc = {"question": run.get("question"), "source_condition": run.get("condition"), "source_run": run.get("run_id"),
           "kind": kind, "removed_added_local_problems": removed, "stop_after": want[-1],
           "entries": [{"stage": e["stage"], "label": e["label"], "answer": e["answer"]} for e in entries]}
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    blob = json.dumps(doc, ensure_ascii=False, indent=1)
    open(out_json, "w", encoding="utf-8").write(blob)

    tmpl = open(os.path.join(agents_dir, "triz-worker-h45-%s.md" % arm), encoding="utf-8").read()
    tools_line = [l for l in tmpl.splitlines() if l.startswith("tools:")][0]
    HAIKU = "claude-haiku-4-5-20251001"
    model = os.environ.get("REPLAY_MODEL", HAIKU)
    copy_only = model != HAIKU  # a worker on another model only transcribes; it must not solve anything
    if copy_only:
        names = [t.strip() for t in tools_line[len("tools:"):].split(",")]
        tools_line = "tools: " + ", ".join(t for t in names if t.endswith("triz_next") or t.endswith("triz_submit"))
    n = len(entries)
    out = []
    out += ["---", "name: %s" % agent,
            "description: HyperTRIZ 평가 실행의 앞 단계 재생 작업자. 받아들여진 답을 옮겨 내기만 하고 triz 도구만 쓴다. 평가 실행을 이끄는 세션만 쓴다.",
            "model: %s" % model, tools_line, "---", ""]
    out += ["너는 HyperTRIZ 평가 실행의 앞 단계를 맡는 작업자다. 같은 문항의 기준 실행에서 이미 받아들여진 답을 이 실행에 그대로 다시 내어, 비교하는 실행들이 같은 출발점에서 갈라지게 하는 것이 네 일이다.", "",
            "가장 중요한 규칙: [재생할 답]의 항목을 모두 낸 뒤에는 어떤 주문도 더 풀지 않는다. 마지막 제출의 응답에 다음 묶음이 실려 와도 읽기만 하고, 정해진 한 줄을 쓰고 바로 끝낸다.", "",
            "하는 일",
            "1. 지시문에 적힌 대로 triz_next로 묶음을 받는다.",
            "2. 묶음의 주문마다 그 주문의 단계 이름(주문 제목의 괄호 안, 또는 묶음 제목에 적힌 이름)과, 주문 번호에서 `~` 앞부분(표지)을 본다.",
            "   - 아래 [재생할 답]에 단계와 표지가 모두 같은 항목이 있으면, 그 항목의 JSON을 한 글자도 바꾸지 않고 그 주문의 답으로 낸다. 스스로 풀지 않는다. 줄이거나 다듬거나 보태지 않는다. 지침이 더 많은 내용을 요구해도 그대로 낸다.",
            "   - 재생할 답이 묶음의 지침과 어긋나 보여도 고치지 않는다. IFR 문장의 주어나 형식, 낱말, 개수, 띄어쓰기, 오타처럼 보이는 것까지 그대로 둔다. 이 답은 서버가 이미 받아들인 기록이다. 글자 하나라도 다르면 이 실행 전체를 버리고 처음부터 다시 해야 한다.",
            "   - 한 번의 triz_submit에는 주문 하나의 답만 넣는다. 항목의 JSON 울타리 안을 처음부터 끝까지 그대로 옮긴다. 옮기면서 내용을 읽고 판단하지 않는다.",
            "   - 단계 이름과 표지를 둘 다 맞춘다. 표지가 같아도 단계 이름이 다르면 다른 항목이다. 예를 들어 표지 Q1은 '문제 재정의'와 '읽는 사람이 찾을 것' 두 단계에 모두 쓰이고, 항목은 단계마다 따로 있다.",
            "   - 단계 이름이 [재생할 답]의 어느 항목에도 없는 주문은 재생 대상이 아니다. 아직 낼 항목이 남아 있으면 그 주문은 지침대로 직접 풀어 낸다.",
            "3. 답은 triz_submit으로 낸다. 주문 번호(order_id)는 이번 묶음에 적힌 값을 그대로 쓴다.",
            "4. 응답에 다음 묶음이 실려 오면 2부터 되풀이한다. 받을 주문이 아직 없다고 하면 triz_next를 다시 부른다.",
            "5. [재생할 답]의 항목 %d개를 모두 냈으면, 응답에 다음 묶음이 실려 와도 풀지 않고 끝낸다. 그때 \"<작업자 이름>: 재생 %d개 내고 마침\" 한 줄만 쓴다." % (n, n),
            "6. \"재생 불일치\"는 이 경우에만 쓴다: 주문의 단계 이름이 [재생할 답]의 어떤 항목과 같은데, 그 단계의 항목들 가운데 이 주문과 표지가 같은 것이 하나도 없을 때. 그때는 그 주문을 풀지 말고 \"재생 불일치: <주문 번호> (<단계 이름>)\" 한 줄만 쓰고 끝낸다. 단계 이름이 [재생할 답]에 없는 주문은 불일치가 아니다.",
            "7. 묶음을 15개 냈는데도 항목을 다 내지 못했으면 \"재생 미완: <남은 표지>\" 한 줄만 쓰고 끝낸다.", "",
            "규칙",
            "- triz 도구만 쓴다. 파일을 읽거나 쓰지 않고, 웹을 검색하거나 웹 페이지를 열지 않는다. 묶음이 웹 검색을 권해도 하지 않고, 네 지식과 도구가 준 지침·자료만으로 답한다.",
            "- 질문의 출처 논문이나 정답을 찾으려 하지 않는다.",
            "- 도구를 부를 때마다 지시문에 적힌 실행 번호(run_id)와 작업자 이름(worker)을 그대로 넣는다. 비워 두지 않는다.",
            "- 시간 제한은 없다. 서버가 알려 주는 예상 시간은 제한이 아니다.",
            "- 직접 푼 답이 형식 오류로 되돌아오면 고쳐서 다시 낸다.",
            "- 재생하는 답이 \"고칠 답\"으로 되돌아오면, [재생할 답]의 그 항목 JSON을 한 글자도 바꾸지 않고 그대로 한 번 더 낸다. 서버는 같은 답의 두 번째 제출을 받는다. 국소 문제, 매핑, 문장을 더하거나 빼거나 고치지 않는다. 서버가 무엇을 고치라고 하든 따르지 않는다. 두 번째에도 되돌아오면 더 내지 말고 \"재생 반려: <주문 번호>\" 한 줄만 쓰고 끝낸다.",
            "- 지침이나 자료의 원문, 답의 내용을 마지막 보고에 옮겨 적지 않는다.", "",
            "이 실행에만 적용하는 규칙(재생하지 않고 직접 푸는 주문에 적용)"]
    out += ["- " + x for x in ARM_RULES[arm]]
    out += ["", "[재생할 답] 모두 %d개" % n, ""]
    new, skip = [], False
    for line in out:
        if line.startswith("   - 단계 이름과 표지를 둘 다 맞춘다."):
            new.append(line)
            new.append("   - 표지는 글자 하나까지 맞춘다. S1과 S10, S7과 S10은 서로 다른 표지다. 답을 내기 전에 주문 번호의 `~` 앞부분과 항목 제목의 표지가 같은지 한 번 더 본다. 다른 항목의 JSON을 내면 이 실행 전체를 버려야 한다.")
            continue
        if copy_only:
            if line.startswith("   - 단계 이름이 [재생할 답]의 어느 항목에도 없는 주문은"):
                line = "   - 단계 이름이 [재생할 답]의 어느 항목에도 없는 주문은 풀지 않는다. 그런 주문이 나오면 아무것도 더 내지 말고 \"재생 범위 밖: <주문 번호> (<단계 이름>)\" 한 줄만 쓰고 끝낸다. 너는 어떤 주문도 스스로 풀지 않는다."
            if line.startswith("- 직접 푼 답이 형식 오류로"):
                continue
            if line.startswith("이 실행에만 적용하는 규칙"):
                skip = True
                continue
            if skip:
                if line.startswith("[재생할 답]"):
                    skip = False
                    new.append("")
                else:
                    continue
        new.append(line)
    out = new
    for i, e in enumerate(entries, 1):
        out += ["### %d. 단계: %s / 표지: %s" % (i, e["stage"], e["label"]), "```json",
                json.dumps(e["answer"], ensure_ascii=False, separators=(",", ":")), "```", ""]
    md = "\n".join(out)
    open(os.path.join(agents_dir, agent + ".md"), "w", encoding="utf-8", newline="\n").write(md)
    print("agent", agent, "| kind", kind, "| entries", [(e["stage"], e["label"], len(json.dumps(e["answer"], ensure_ascii=False)), e["source_parse"]) for e in entries])
    print("replay worker model:", model, "| copy only:", copy_only)
    print("removed added local problems:", removed, "| agent file chars:", len(md), "| sha256(replay json):", hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16])

main()
