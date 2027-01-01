# 심사와 분석 도구

대조 실험의 해법을 출처를 가리고 심사해 실행별 유용 원리 수를 세고, 계획서 8절의 분석을 낸다. Python 3 표준 라이브러리만 쓴다. 심사 모델을 부르는 코드는 없다. 심사 세션이 `judge/`와 `group/`의 자료를 읽고, 그 답을 글자 그대로 `verdicts/`와 `groups/`에 저장한다.

## 쓰는 순서

```
python -I verify_baseline.py <단일 호출 세션 폴더> <입력 폴더> <기준선 폴더>
python -I build_all.py settings.json          # 실행이 끝날 때마다, 심사 답이 모일 때마다 다시 돌린다
python -I build_all.py settings.json --partial --only Q-004   # 시험용. 다른 폴더에 쓴다
python -I selftest.py <시험 폴더> A=solutions/Q-004_A.jsonl [B=... D=...] [--run-dir A=<수집 폴더>]
```

`build_all.py`는 끝난 실행의 해법을 뽑고, 다섯 실행과 단일 호출 답이 모두 있는 문항의 심사 묶음, 회차별 작업 목록(`round<N>_tasks.tsv`), 진행자 지시문(`leader_round<N>.txt`)을 만든다. 세 회차의 답이 모이면 다수결과 원리 묶기 작업을, 묶기 답이 모이면 분석을 낸다. 답이 하나라도 있는 묶음은 다시 만들지 않는다. 설정 항목은 파일 첫머리에 적혀 있다.

`manifest.json`의 경로는 이 파일이 있는 폴더를 기준으로 적는다.

```
{"baseline_answers": "solutions/baseline/answers.csv",
 "questions": {"Q-004": {"input": "inputs/Q004_input.json",
   "solutions": {"A": "solutions/Q-004_A.jsonl", "A_r2": "...", "B": "...", "C": "...", "D": "...", "BASE": "solutions/baseline/Q-004_BASE.jsonl"},
   "runs": {"A": "runs/Q-004_A", "A_r2": "...", "B": "...", "C": "...", "D": "..."},
   "tokens": {"A": "tokens/Q-004_A.json", "A_r2": "...", "B": "...", "C": "...", "D": "..."}}}}
```

`batch_manifest.csv`는 묶음마다 한 줄이다: `kind`(judge 또는 group), `question`, `round`, `batch`, `items`(해법 수), `seed`, `prompt_sha256`(지시문), `batch_sha256`(묶음 파일), `file_unchanged`(지금 파일의 해시가 같은지).

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `build_refs.py` | 세션 기록에서 병합 검토가 본 항목(E 번호)이 어느 1차 묶음인지 읽어 번호만 적는다. 원 아이디어 번호(U 번호)의 규칙도 실행마다 다시 확인한다. 서버 지침의 글은 옮기지 않는다. 검토 주문이 둘 이상인 실행에는 꼭 필요하다 |
| `extract_solutions.py` | 병합 검토를 마친 고유 해법마다 한 줄. 검토가 없거나 번호를 풀 수 없으면 1차 묶음을 쓰고 `merge_stage`에 `first_stage_group`이라고 적는다 |
| `extract_baseline.py` | 단일 호출의 답을 번호 매긴 방안으로 나눈다. 못 나눈 답은 `answers.csv`의 `problems`에 적고 원문을 따로 둔다 |
| `verify_baseline.py` | 단일 호출의 답마다 모델, 읽은 파일, 입력 글의 해시, 쓴 도구를 확인하고 문항마다 한 파일로 둔다 |
| `stage_tokens.py` | 실행의 출력 토큰을 단계별로 나눈다 |
| `build_all.py` | 위 과정을 한 번에 돌린다 |
| `check_verdicts.py` | 작업 목록에서 답이 없거나 형식이 틀린 묶음을 찾는다. 판정 내용은 보여 주지 않는다 |
| `audit_judges.py` | 심사가 끝난 뒤 세션 기록에서 심사자마다 모델, 쓴 도구, 읽고 쓴 파일이 맡긴 묶음과 답 파일뿐인지, 이끄는 세션이 묶음이나 답을 열었는지 확인한다 |
| `latex_tables.py` | 비교마다 CSV와 LaTeX 배열. 값이 없는 배치도 만든다 |
| `make_batches.py` | 한 문항의 해법을 모두 섞어 출처 표시를 지우고 25개 이하의 묶음을 회차마다 다른 순서로 만든다 |
| `merge_verdicts.py` | 세 회차를 합쳐 다수결을 내고 출처를 붙인다. 읽지 못한 판정이 있으면 `missing.csv`에 적고 종료 코드 2로 끝난다. 다 읽히면 유용 해법의 원리 묶기 자료를 만든다 |
| `analyze.py`, `stats.py` | 계획서 8절의 분석. CSV 표와 `report.md` |
| `../../AB/_judging/` | 심사 계획서, 심사와 묶기 지시문, 심사 에이전트 정의, 제외 목록 |
| `selftest.py` | 모의 판정으로 전체를 돌려, 심어 둔 답을 표가 그대로 돌려주는지 확인한다. 실제 심사 결과가 아니다 |

## 해법 기록의 항목

| 항목 | 뜻 |
| --- | --- |
| `solution_id` | 서버가 붙인 해법 번호. 대표 아이디어의 국소 문제 줄 + `-U` + 순번 |
| `title`, `principle`, `mechanism` | 대표 항목의 이름, 병합 검토가 적은 원리, 1차 묶음의 인과 경로. 묶이지 않고 남은 아이디어는 `mechanism`이 비고, 검토가 언급하지 않은 해법은 `principle`이 빈다 |
| `implementation` | 대표 항목의 첫 원 아이디어의 글 |
| `tracks`, `rows` | 병합된 원 아이디어의 발상 트랙별 수, 국소 문제 줄과 종류(`original`, `added`) |
| `origin` | 원래 쌍에서만, 더한 쌍에서만, 둘 다. `origin_ideation`은 범위마다 한 번 도는 "알려진 해법 모으기"를 뺀 값 |
| `raw_idea_count`, `raw_refs`, `versions` | 병합된 원 아이디어 수와 번호, 같은 원리 안에 남겨 둔 버전들 |
| `selected_for_research`, `later` | 후단 연구 대상인지, 후단에서 더해진 글. 심사 자료에는 넣지 않는다 |

## 공개할 때

`work/<문항>/private/`에는 해법의 출처가 들어 있다. 심사가 끝나기 전에는 심사 세션이 읽을 수 있는 곳에 두지 않고, 끝난 뒤에 함께 공개한다. 세션 기록의 원본은 올리지 않는다.

## 평가의 자리와 조건

- 대조 실험(AB-01, AB-02, AB-03, AB-07, AB-13)의 심사와 분석에 쓴다. 논문의 연구 질문 2(확장의 값)이며, 토큰당 값은 연구 질문 4에도 쓴다. 절 번호는 [`../../AB/README.md`](../../AB/README.md)의 표를 따른다.
- 대상과 표본, 심사 모델(`claude-sonnet-5-6`), 도구, 산출물의 열 이름은 [`../../AB/_judging/README.md`](../../AB/_judging/README.md)에 있다.
- **지금 상태: 스크립트만 고정했다(커밋 `13668db`, 감사 도구는 `e544f23`). 심사도 분석 결과도 아직 없다.**

`audit_judges.py`의 명령과 출력은 이렇다.

```
python -I audit_judges.py <세션 사본 폴더> <작업 목록> <out.csv> [--model claude-sonnet-5-6] [--agent-type ab-judge-s56]
```

`--agent-type`의 기본값은 MA의 심사자(`ma-judge-s56`)이므로 대조 실험에서는 꼭 적는다. 출력 CSV의 열은 `role`, `agent`, `batch`, `agent_type`, `models`, `tools`, `reads`, `writes`, `handback_chars`, `finished`, `flags`다. 걸린 것이 있으면 종료 코드 1이다.

## 점검, 달라진 점, 다시 검증하는 방법

- `selftest.py`와 `audit_judges.py`를 돌린 결과: 기록 없음. 자체 점검은 실제 실행의 해법 파일(`extract_solutions.py`의 출력)이 있어야 돈다. 실행 기록이 올라온 뒤 돌려 출력을 `RECORD_LOG.md`에 적는다.
- 달라진 점은 [`../../DEVIATIONS.md`](../../DEVIATIONS.md)에 적는다. 심사와 분석 스크립트에 해당하는 행은 아직 없다.
- 심사 답이 올라온 뒤 `merge_verdicts.py <manifest.json> <문항> <작업 폴더>`와 `analyze.py <manifest.json> <작업 루트> <출력 폴더> --exclusions <exclusions.json>`을 다시 돌려 공개한 표와 견준다.
- 스크립트의 해시 목록: 기록 없음. 심사 뒤에 고쳤는지는 `git log -- evaluations/tools/judge`로 본다.

## 한계와 아직 하지 않은 것

심사 방법의 한계는 `JUDGE_PROTOCOL.md` 7절에 있다. `build_refs.py`, `stage_tokens.py`, `verify_baseline.py`, `audit_judges.py`는 공개하지 않는 세션 기록을 읽으므로 저장소만으로는 다시 돌릴 수 없고, 출력만 확인할 수 있다.
