# 대조 실험의 계획서와 고정한 것

대조 실험(AB-01, AB-02, AB-03, AB-07, AB-13)을 실행하기 전에 고정한 계획서, 문항 표본, 작업자 규칙을 둔다. 평가 자체의 설명은 [`../AB/README.md`](../AB/README.md), 심사 방법은 [`../AB/_judging/README.md`](../AB/_judging/README.md)에 있다.

## 무엇을 위한 것인가

계획을 결과보다 먼저 정했다는 증거다. 논문의 연구 질문 2(확장의 값)에 쓰는 대조 실험의 조건과 분석 방법이 여기 있다. 토큰 수와 시간은 연구 질문 4(비용과 쓰임)에도 쓴다. 이 폴더의 절 번호는 본문 확정 뒤 기재. 평가마다의 절 번호는 최상위 README 2.1절에 있다.

## 대상과 표본

21문항에서 예외 실행인 Q-018을 빼고, 최종 검토 아이디어 수로 아래 10문항과 위 10문항을 나눈 뒤 시드 20270101로 3문항씩 뽑았다. 실행 순서는 Q-004, Q-001, Q-007, Q-003, Q-006, Q-013이다. 단일 호출(AB-13)은 Q-018을 뺀 20문항 모두다.

## 고정한 조건

| 항목 | 값 |
| --- | --- |
| 생성 모델 | `claude-haiku-4-5-20251001`. 이끄는 세션과 작업자 모두 |
| 워크플로 작업자의 도구 | `mcp__hypertriz__`의 `triz_next`, `triz_submit`, `triz_status`, `triz_search_effects`, `triz_lookup` |
| 단일 호출 작업자의 도구 | Read. 자기 문제 파일 하나를 한 번 읽는다 |
| 웹 검색 | 쓰지 않음(문헌 검색과 웹 페이지 열기도 쓰지 않음) |
| 입력 | 평가셋의 D열(질의)과 F열(변경 불가 제약) 전문. 분야(`lane`)는 비운다 |
| 깊이 | `standard` |
| 정할 수 없는 값 | 온도 같은 표본 추출 값. 그래서 A를 두 번 실행해 잡음을 잰다 |

## 파일

| 파일 | 내용 |
| --- | --- |
| `PROTOCOL.md` | 계획서. 커밋 `311271c`로 고정했고 그 뒤 고치지 않았다 |
| `AMENDMENT-01.md` | 변경 1. 같은 문항의 실행들이 앞 단계의 답을 공유하고, 더한 국소 문제는 스크립트로 지운다 |
| `draw_sample.py` | 문항을 뽑는 코드. 인자는 `REPO [출력 파일]` |
| `sample.json` | 뽑은 결과. `seed`(시드), `excluded`(뺀 문항), `rule`(규칙), `final_reviewed_ideas`(문항별 최종 검토 아이디어 수), `lower`와 `upper`(아래와 위 10문항), `picked_lower`와 `picked_upper`(뽑힌 문항), `run_order`(실행 순서) |
| `worker_rules/triz-worker-h45-a.md` ~ `-d.md` | 조건 A, B, C, D의 작업자 정의. 마지막의 "이 실행에만 적용하는 규칙"만 서로 다르다 |
| `worker_rules/replay-template.md` | 재생 작업자 정의의 틀 |
| `worker_rules/baseline-h45.md` | 계획서를 고정할 때의 단일 호출 작업자 정의. 쓰지 않는다 |
| `worker_rules/baseline-h45r.md` | 실제로 쓰는 단일 호출 작업자 정의 |
| `worker_rules/triz-worker-h55-a.md` | CT-01의 작업자 정의. 조건 A의 정의와 이름, 설명, 모델 줄만 다르다 |

변경 1 뒤에는 조건 B와 D도 더한 국소 문제를 작업자 규칙이 아니라 재생 목록에서 지워 끈다. `replay-template.md`는 커밋 `c3784fc` 때의 글이다. 지금 쓰는 재생 규칙은 그 뒤 세 번 보강한 `../tools/make_replay.py`에 있으며, 둘이 다르면 스크립트의 글이 맞다.

## 절차

1. 계획서, 표본, 작업자 규칙을 커밋한다(`311271c`).
2. 문항마다 A를 실행하고 기록을 수집한다.
3. A의 답으로 재생 목록을 만들어 A 반복, B, C를 실행하고, C의 답으로 D를 실행한다.
4. 수집과 점검은 [`../tools/README.md`](../tools/README.md)의 명령으로 한다.

## 점검과 결과

- 표본 재현: `draw_sample.py`를 다시 돌린 파일이 `sample.json`과 같다(2027-01-01, `RECORD_LOG.md`를 쓸 때 확인).
- 계획서 불변: 커밋 `311271c` 뒤 `PROTOCOL.md`에 바뀐 줄이 없다(같은 때 확인).

## 계획과 달라진 점

[`../DEVIATIONS.md`](../DEVIATIONS.md)의 1행(저장 위치), 3행(시범 실행), 4행(앞 단계 공유), 5행(재생 작업자), 6행(단일 호출의 입력), 7~8행(재생 작업자 규칙), 14~15행(재생 절차 보강)이다.

## 다시 검증하는 방법

```
python -I evaluations/_protocol/draw_sample.py . OUT/sample.json   # sample.json과 같아야 한다
git log --date=iso --format="%h %ad" -- evaluations/_protocol/PROTOCOL.md   # 311271c 한 줄
git diff 311271c HEAD -- evaluations/_protocol/PROTOCOL.md   # 출력 없음
```

실행 기록이 올라오면 `run.json`의 `started_at`(UTC)을 위 커밋 시각(한국 시간)과 견주어 계획이 먼저인지 본다.

## 한계와 아직 하지 않은 것

- 6문항에서 양측 부호 검정이 낼 수 있는 가장 작은 확률은 0.03125다. 이보다 강한 결론은 내지 않는다.
- 앱의 판본과 서버의 판본: 기록 없음.
- 단일 호출 지시문 파일을 만든 스크립트와 그 파일(`eval_inputs/`): 기록 없음.
- 나머지 한계는 `PROTOCOL.md` 9절과 `AMENDMENT-01.md` 4절에 있다.
