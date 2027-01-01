# 대조 실험의 심사 방법

**지금 상태(2027-01-01 13:45Z): 지시문, 심사 모델, 회차 수, 시드는 커밋 `13668db`에서 고정한 그대로다. 합치는 규칙은 첫 판정 전에 한 번 개정했다(`JUDGE_PROTOCOL.md`의 개정 1). 아래 글이 개정 1과 다르면 `JUDGE_PROTOCOL.md`를 따른다. Q-004, Q-001, Q-003은 유용성 심사 세 회차(회차마다 17묶음), 원리 묶기 세 회차(문항마다 한 묶음), 분석이 끝났다. 판정과 결과는 `main/`에 있고 10절에 요약했다(예비 결과, 사람의 확인 전). 나머지 세 문항은 보류 중이다(`main/held.csv`).**

## 1. 무엇을 재는가

대조 실험([`../README.md`](../README.md))의 해법이 유용한지, 유용한 해법이 서로 다른 원리 몇 개인지를 판정한다. 논문의 연구 질문 2(확장의 값)에 쓴다. 심사자의 신뢰도(JR-01)는 논문 4.4절이고, 회차 사이의 일치, 순서를 바꿨을 때의 유지, 답 길이와의 상관을 이 심사의 답에서 계산한다.

## 2. 대상과 표본

문항마다 다섯 실행의 병합을 마친 고유 해법 전부와 같은 문항의 단일 호출 답에 있는 방안 전부다. 표본을 뽑지 않는다. 다섯 실행이 모두 끝난 문항만 묶음을 만든다.

## 3. 조건

- 심사 모델: `claude-sonnet-5-6`. 도구는 Read와 Write뿐이고 웹 검색은 쓰지 않는다.
- 입력: 묶음 파일 하나. 지시문, 문제, 고정 제약, 해법(이름, 작동 원리, 구현)이 모두 들어 있다. 조건과 실행의 표시는 지운다.
- 3회 심사. 회차마다 순서가 다르고, 묶음은 25개 이하, 묶음마다 새 대화다. 시드는 20270101이다.

## 4. 절차

| 단계 | 스크립트(`../../tools/judge/`) |
| --- | --- |
| 단일 호출 답의 점검 | `verify_baseline.py <단일 호출 세션 폴더> <입력 폴더> <기준선 폴더>` |
| 해법 추출, 묶음, 작업 목록 | `build_all.py settings.json` |
| 심사 | 이끄는 세션이 `ab-judge-s56`을 열 개씩 띄운다 |
| 빠진 답 찾기 | `check_verdicts.py <작업 목록>` |
| 다수결, 원리 묶기 자료 | `merge_verdicts.py`(`build_all.py`가 부른다) |
| 원리 묶기(3회) | 같은 심사 에이전트 |
| 분석 | `analyze.py`(`build_all.py`가 부른다) |
| 심사자 감사 | `audit_judges.py <세션 사본 폴더> <작업 목록> <out.csv> --agent-type ab-judge-s56` |

## 5. 산출물

지금 있는 파일이다.

| 파일 | 내용 |
| --- | --- |
| `JUDGE_PROTOCOL.md` | 심사 계획서. 대상, 합치는 규칙, 빼는 규칙, 1차와 2차 비교 |
| `JUDGE_PROMPT.md` | 해법 심사 지시문(G, C, M) |
| `GROUP_PROMPT.md` | 같은 작동 원리끼리 묶는 지시문 |
| `ab-judge-s56.md` | 심사 에이전트의 정의 |
| `exclusions.json` | 제외 목록. `rule`, `entries`(`question`, `condition`, `local_problem_id`, `accepted_checks`, `reason`). 지금은 Q-004 D의 S3-IFR1 한 건 |

심사 뒤에 나온 표와 열이다. 표는 `main/work/<문항>/v1/tables/`, 분석은 `main/analysis_Q004v1_Q001v1_Q003v1/`에 있다.

| 파일 | 열 |
| --- | --- |
| `main/batch_manifest.csv` | `kind`, `question`, `version`, `round`, `batch`, `items`, `seed`, `prompt_sha256`, `batch_sha256` |
| `tables/verdicts.csv` | 해법마다 한 줄. `question`, `key`, `run`, `solution_id`, `origin`, `origin_ideation`, `rows`, `raw_idea_count`, `selected_for_research`, `chars_shown`, `cut`, `leak_words`, 회차별 판정(`G_r1`, `useful_r1` 등), 다수결(`G`, `C`, `M`, `useful`, `useful_by_criterion`), 일치 여부(`agree_*`), `rounds_read`, `unresolved` |
| `tables/per_run.csv` | `question`, `run`, `solutions`, `G1`, `C1`, `M0`, `M1`, `M2`, `useful_solutions`, `useful_by_criterion`, `unresolved`, `all_rounds_agree_on_useful` |
| `tables/missing.csv`, `tables/reply_problems.csv` | `round`, `batch`, `key` / `batch`, `file`, `key`, `problem` |
| `main/analysis_Q004v1_Q001v1_Q003v1/*.csv` | `runs`(실행별 결과), `contrasts`(대비), `differences_by_question`, `principles`, `origin`, `overlap`, `grouping`, `exclusions`, `judge_agreement`, `judge_order`, `judge_position`, `judge_length`. 글로 읽는 결과는 `report.md` |

## 6. 점검과 결과

| 점검 | 결과 |
| --- | --- |
| 지시문 두 개의 SHA-256이 계획서의 값과 같은가 | 같다(2027-01-01, `RECORD_LOG.md`를 쓸 때 확인) |
| 모의 판정으로 전체를 돌리는 `selftest.py` | 돌린 기록 없음 |
| 심사자가 맡은 묶음만 읽었는가(`audit_judges.py`) | 유용성 심사 51명과 원리 묶기 9명 모두 `claude-sonnet-5-6`만 썼고 자기 묶음 하나를 읽고 답 하나를 썼다. 표시된 심사자 0. 진행 세션은 묶음과 답을 읽지 않았다(`main/audit/`, 10절) |
| 회차 사이의 일치도(Fleiss κ, 0.6 아래면 표에 표시) | 유용 판정 κ 0.78(G 0.78, C 1.00, M 0.77), 0.6 아래 없음. 원리 묶기의 회차 사이 조정 랜드 지수 0.74~0.93 |

## 7. 계획과 달라진 점

심사 방법에서 달라진 점은 [`../../DEVIATIONS.md`](../../DEVIATIONS.md)의 2027-01-01 AB 행들에 있다: 합치는 규칙의 개정 1, 판정 뒤의 단계를 잠근 폴더에 바로 돌린 것, 원리 묶기를 총괄 세션이 직접 맡긴 것. 심사 대상에 영향을 주는 것은 [`../../DEVIATIONS.md`](../../DEVIATIONS.md)의 8~9행(Q-004 D), 10행과 14행(Q-001 B), 12행과 16행(Q-018 보충 답)이다.

## 8. 다시 검증하는 방법

```
tr -d '\r' < evaluations/AB/_judging/JUDGE_PROMPT.md | sha256sum   # 36ba82b60adaf336d09360db88871346e37cd45f5652616498ce17966658d345
tr -d '\r' < evaluations/AB/_judging/GROUP_PROMPT.md | sha256sum   # 23c7f50ee3e223b54a5f07514d0f62d89d44160366f1398ab36dc1e66a635074
git log --date=iso --format="%h %ad" -- evaluations/AB/_judging/JUDGE_PROTOCOL.md   # 13668db 한 줄
```

판정에서 표를 다시 만드는 명령은 10절에 있다.

## 9. 한계와 아직 하지 않은 것

- 세 문항(Q-004, Q-001, Q-003)만 심사와 분석이 끝났다. Q-007, Q-013, Q-006의 심사와 사람 평가자 대조는 아직 하지 않았다. JR-01에 필요한 사람 심사 표본도 없다.
- `tools/judge/` 스크립트의 해시 목록은 기록 없음. 분석 스크립트가 심사 뒤에 바뀌었는지는 git 이력으로 본다.
- 심사자가 다른 파일을 읽지 못하게 막는 장치는 없다. 끝난 뒤 감사로 확인한다.
- 나머지 한계는 `JUDGE_PROTOCOL.md` 7절에 있다.

## 10. 세 문항의 심사와 분석 (2027-01-01)

**대상.** Q-004, Q-001, Q-003의 실행 17건(조건 A, B, C, D와 단일 호출. Q-004와 Q-001은 A 반복 포함)이 낸 해법 415건이다(Q-004 149, Q-001 124, Q-003 142). 묶음은 `main/work/<문항>/v1/judge/`에 있다. 묶음의 해시(`main/batch_manifest.csv`)는 첫 판정 전에 커밋 `c044515`(13:21Z)에 넣었고, 첫 심사자는 13:23:19Z에 시작했다.

**유용성 심사.** 회차마다 진행 세션 하나(`claude-sonnet-5-6`)가 17묶음을 `ab-judge-s56` 심사자에게 하나씩 맡겼다. 지시문은 두 줄(묶음 파일, 답을 쓸 파일)이다. 세 회차가 13:23:19Z에서 13:32:59Z 사이에 돌았다. 51묶음 모두 첫 답이 유효했고 다시 맡긴 묶음은 없다.

**합치기.** `merge_verdicts.py`(커밋 `c044515`의 판)를 문항마다 잠근 폴더에 돌렸다. 빠진 판정 0, 무효 답 0이다. 유용 판정을 받은 해법은 Q-004 46건, Q-001 37건, Q-003 33건이다. 세 기준을 한 회차에서 함께 채운 해법으로 세어도, 기준마다 다수결을 따로 내어 세어도 같은 수다(`tables/per_run.csv`).

**원리 묶기.** 유용 해법을 문항마다 한 묶음으로, 순서를 바꿔 세 번 묶었다(9묶음, `work/<문항>/v1/group/`, 답은 `groups/`). 심사자는 같은 `ab-judge-s56`이다. 이 단계는 진행 세션을 따로 두지 못해 평가를 총괄하는 세션이 같은 두 줄 지시문으로 직접 맡겼다(13:39:46Z~13:40:21Z, `DEVIATIONS.md`). 아홉 답이 모두 첫 답에서 유효했다.

**감사.** `audit_judges.py`의 결과는 유용성 심사 회차마다 `judges 17: clean 17, flagged 0`, 원리 묶기 `judges 9: clean 9, flagged 0`이다. 심사자 60명 모두 `claude-sonnet-5-6`만 썼고 묶음 파일 하나를 읽고 답 파일 하나를 썼다. 진행 세션이 묶음이나 답 파일을 읽은 기록은 없다. 1회차와 3회차의 진행 세션이 앱의 세션 메모 폴더를 한 번 목록 조회했고 결과는 비어 있었다. 원리 묶기의 감사 표에서 진행 세션 행은 총괄 세션의 다른 작업이 함께 잡혀 호출 목록을 싣지 않았다(`main/audit/`).

**분석.** `analyze.py`(같은 판)를 `build_all.py`가 쓰는 인자로 돌렸다. 결과는 `main/analysis_Q004v1_Q001v1_Q003v1/`에 있고 글로 읽는 결과는 그 안의 `report.md`다.

실행별 유용 원리 수(1차 변수):

| 문항 | A | A 반복 | B | C | D | 단일 호출 |
| --- | --- | --- | --- | --- | --- | --- |
| Q-001 | 8 | 2 | 8 | 4 | 5 | 3 |
| Q-003 | 7 | 없음 | 3 | 10 | 4 | 2 |
| Q-004 | 7 | 9 | 9 | 9 | 4 | 3 |

대비(문항 3개, 구간은 문항을 다시 뽑은 95%):

| 대비 | 평균 차이 | 문항별 방향(증가/같음/감소) | 95% 구간 |
| --- | --- | --- | --- |
| 국소 IFR 확장의 주효과, ((A+C)−(B+D))/2 | 2.00 | 2/0/1 | −0.50~5.00 |
| 깊이 2 자원의 주효과, ((A+B)−(C+D))/2 | 1.00 | 2/0/1 | −2.00~3.50 |
| 교호작용, (A−B)−(C−D) | −2.67 | 1/0/2 | −7.00~1.00 |
| 반복 실행의 차이, A−A 반복(문항 2개: Q-001 +6, Q-004 −2) | 2.00 | 1/0/1 | 내지 않음 |
| 워크플로 대 단일 호출, A−단일 호출 | 4.67 | 3/0/0 | 4.00~5.00 |

**읽는 법.** 문항이 셋이라 어떤 대비도 검정으로 가를 수 없다(부호를 바꾸는 순열 검정이 낼 수 있는 가장 작은 확률이 0.25다). 같은 조건을 다시 돌렸을 때의 차이(Q-001에서 6, Q-004에서 2)가 두 구조의 주효과 평균(2.00, 1.00)과 같거나 크다. 그러므로 두 구조의 효과는 이 자료에서 실행 간 변동과 구별되지 않는다. 단일 호출과 견주면 세 문항 모두에서 조건 A의 유용 원리가 많았다(7~8개 대 2~3개). 출력 토큰은 조건 A가 실행당 162만~184만, 단일 호출이 4.7천~9.4천이다. Q-004의 조건 D에는 예외(S3-IFR1)가 있어 그 문항을 뺀 집계를 `report.md` 0절에 나란히 두었다.

**한계.**

- 세 문항의 결과다. Q-007, Q-013, Q-006은 보류 중이고, A 반복은 두 문항뿐이다.
- 심사자는 한 모델의 세 회차다. 유용 판정의 Fleiss κ는 0.78이지만 일치가 정확하다는 증거는 아니며 사람의 판정과 견주지 않았다.
- 심사자 60명 모두의 문맥에 작업 폴더의 자동 메모 색인(메모의 제목과 한 줄 설명)이 실려 있었다. 색인은 이 자료가 AI와 TRIZ에 관한 학위 논문의 것이고 대조 검증이 필요한 항목이 있다는 것을 알린다. 조건의 내용, 가설, 해법의 출처, 기대하는 답은 없다. 판정에 영향이 없었다고 증명할 수는 없다.
- 출처를 가렸지만 단서가 남는다. 단일 호출의 해법은 평균 209자, 워크플로의 해법은 316자다. 워크플로의 용어가 남은 해법이 13건, 길이 한도에 잘린 해법이 2건이다. 글자 수와 유용 판정의 상관은 −0.07이다.
- 묶음 안에서 뒤에 놓인 해법일수록 유용 판정이 많았다(앞 1/3 0.24, 가운데 0.28, 뒤 0.31). 회차마다 순서를 바꾸어 다수결을 냈지만 자리의 영향이 없다고 할 수 없다.
- 심사 대상에는 서버가 연구 후보로 내놓지 않은 해법도 들어 있다. 계획서가 병합 검토의 원리 하나를 해법 하나로 세기 때문이다. 그 수와, 이 해법을 뺀 집계(판정 뒤에 더하는 민감도 분석)는 다음 기록에서 다룬다.
- 원리 묶기는 회차에 따라 원리 수가 달랐다(Q-004에서 26, 21, 22개). 실행별 유용 원리 수는 세 묶기 가운데 가장 작은 값과 큰 값이 1개 안에서 다르고, 단일 호출의 Q-003만 2개 다르다(`report.md` 12절).

**다시 검증하는 방법.** 저장소 최상위에서, `OUT`은 저장소 밖의 빈 폴더다. 이 폴더의 파일은 `.gitattributes`로 줄바꿈 변환을 꺼 두었다(잠금이 파일의 해시를 보기 때문이다).

```
python -I evaluations/tools/judge/analyze.py evaluations/AB/_judging/main/manifest.json evaluations/AB/_judging/main/work OUT/analysis --layout-questions Q-004,Q-001,Q-003 --exclusions evaluations/tools/judge/exclusions.json
diff -r OUT/analysis evaluations/AB/_judging/main/analysis_Q004v1_Q001v1_Q003v1   # 출력 없음
cp -r evaluations/AB/_judging/main/work OUT/work
python -I evaluations/tools/judge/merge_verdicts.py OUT/work/Q-004/v1/manifest.json Q-004 OUT/work/Q-004/v1   # 149 solutions, 46 useful, 0 verdicts missing, 0 reply problems, 3 grouping files
diff -r OUT/work/Q-004/v1 evaluations/AB/_judging/main/work/Q-004/v1   # 출력 없음
```

감사는 세션 기록이 있어야 해서 저장소만으로 다시 돌릴 수 없다.
